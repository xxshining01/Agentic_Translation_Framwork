#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Watchdog & Auto-Shutdown Daemon (v1.0)
คอยดักจับการทำงานของคำสั่ง `python atf.py prepare-triad`
เมื่อโพรเซสหยุดทำงาน (ไม่ว่าจะทำงานจบครบ 100%, เกิด Error แครช หรือถูกสั่งหยุด):
ระบบจะรอ 15 วินาทีเพื่อให้ไฟล์ Checkpoint/Map บันทึกลงดิสก์เรียบร้อย
จากนั้นจะสั่ง Force Shutdown เครื่องคอมพิวเตอร์อัตโนมัติทันที
"""

import os
import sys
import time
import json
import subprocess
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from atf.core.manifest_loader import load_manifest  # noqa: E402

_TLAS_DIR = load_manifest().get("output_tlas_dir") or ""
CHECKPOINT_PATH = os.path.join(_TLAS_DIR, "checkpoints", "triad_resolution_checkpoint.json")
FINAL_MAP_PATH = os.path.join(_TLAS_DIR, "triad_resolution_map.json")
TARGET_CMD_KEYWORD = "prepare-triad"


def log(msg: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] [ATF Watchdog] {msg}", flush=True)


def find_target_processes():
    """ค้นหาโพรเซส python ที่กำลังรัน prepare-triad ทั้งหมด"""
    target_pids = []
    try:
        import psutil
        for p in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = p.info.get('cmdline') or []
                cmd_str = " ".join(cmdline).lower()
                # ต้องเป็นโพรเซส python และมีคำสั่ง prepare-triad แต่ไม่ใช่ตัว watchdog เอง
                if "python" in p.info.get('name', '').lower() and TARGET_CMD_KEYWORD in cmd_str and "watchdog" not in cmd_str:
                    target_pids.append(p.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except ImportError:
        # Fallback กรณีไม่มี psutil ใช้ wmic/tasklist
        try:
            output = subprocess.check_output('wmic process where "name like \'%python%\'" get ProcessId,CommandLine', shell=True, text=True)
            for line in output.strip().split("\n"):
                if TARGET_CMD_KEYWORD in line.lower() and "watchdog" not in line.lower():
                    parts = line.strip().split()
                    if parts and parts[-1].isdigit():
                        target_pids.append(int(parts[-1]))
        except Exception as e:
            log(f"WMIC query error: {e}")
    return target_pids


def get_progress():
    """อ่านความคืบหน้าปัจจุบันจาก Checkpoint"""
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                batches = len(data.get("completed_batches", []))
                rows = data.get("total_resolved_rows", 0)
                return f"{batches}/69 Batches ({rows} rows)"
        except Exception:
            pass
    return "Unknown"


def execute_shutdown(reason: str):
    """สั่ง Force Shutdown เครื่องผ่านคำสั่ง shutdown ของ Windows"""
    log("=" * 60)
    log(f"🚨 [SHUTDOWN TRIGGERED] สาเหตุ: {reason}")
    log(f"📊 สถานะความคืบหน้าล่าสุด: {get_progress()}")
    final_exists = os.path.exists(FINAL_MAP_PATH)
    log(f"💾 ไฟล์ผลลัพธ์สุดท้าย (triad_resolution_map.json): {'พบไฟล์แล้ว ✅' if final_exists else 'ยังไม่พบ'}")
    log("⏳ กำลังหน่วงเวลา 15 วินาทีเพื่อให้ I/O และ Checkpoint เขียนลงดิสก์สมบูรณ์...")
    time.sleep(15)

    msg = f"ATF Watchdog: Task finished or stopped ({reason}). Auto-shutting down PC."
    log("🔌 สั่ง Force Shutdown เครื่องทันที (นับถอยหลัง 30 วินาที)...")
    shutdown_cmd = f'shutdown /s /f /t 30 /c "{msg}"'
    os.system(shutdown_cmd)
    log("✅ ส่งคำสั่ง Shutdown เข้า Windows เรียบร้อยแล้ว ราตรีสวัสดิ์ครับ")


def main():
    log("=" * 60)
    log("🛡️ ATF WATCHDOG & AUTO-SHUTDOWN DAEMON ACTIVE")
    log(f"🎯 เป้าหมาย: ดักจับโพรเซส '{TARGET_CMD_KEYWORD}'")
    log(f"📊 สถานะปัจจุบัน: {get_progress()}")
    log("=" * 60)

    # 1. ค้นหาโพรเซสเป้าหมายตอนเริ่มต้น
    initial_pids = find_target_processes()
    if initial_pids:
        log(f"👀 ตรวจพบโพรเซส prepare-triad กำลังทำงานอยู่! PID(s): {initial_pids}")
    else:
        log("⚠️ ไม่พบโพรเซส prepare-triad ในขณะนี้ รอตรวจจับเป็นเวลา 30 วินาทีเผื่อเพิ่งเริ่มรัน...")
        for _ in range(6):
            time.sleep(5)
            initial_pids = find_target_processes()
            if initial_pids:
                log(f"👀 ตรวจพบโพรเซส prepare-triad แล้ว! PID(s): {initial_pids}")
                break

    if not initial_pids:
        log("❌ ไม่พบโพรเซส prepare-triad กำลังทำงาน จะดำเนินการปิดเครื่องทันที...")
        execute_shutdown("No active prepare-triad process found at startup")
        return

    # 2. ลูปเฝ้าระวัง (Monitor Loop)
    consecutive_absent = 0
    poll_interval = 6  # ตรวจเช็คทุก 6 วินาที

    while True:
        time.sleep(poll_interval)
        current_pids = find_target_processes()

        if current_pids:
            consecutive_absent = 0
            progress = get_progress()
            log(f"🟢 [Running] PID: {current_pids} | ความคืบหน้า: {progress}")
        else:
            consecutive_absent += 1
            log(f"⚠️ ไม่พบโพรเซส prepare-triad (ยืนยันครั้งที่ {consecutive_absent}/2)...")
            # ต้องไม่พบติดต่อกัน 2 รอบ (~12 วินาที) เพื่อป้องกัน Glitch ระหว่างการเปลี่ยนสถานะ
            if consecutive_absent >= 2:
                log("🛑 โพรเซส prepare-triad สิ้นสุดการทำงานแล้ว!")
                execute_shutdown("prepare-triad process has terminated (Completed or Stopped)")
                break


if __name__ == "__main__":
    main()
