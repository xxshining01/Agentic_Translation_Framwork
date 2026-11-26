#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Process Watchdog & Auto-Shutdown Guard (v1.0 - Windows)
=====================================================================
เฝ้าดูโพรเซสงานแปล/เตรียมข้อมูล ATF ที่กำลังรันอยู่ (ไม่ต้องสั่งรันงานแปลใหม่!)
เมื่อโพรเซสเป้าหมายหยุดทำงานไม่ว่าจะด้วยสาเหตุใดก็ตาม (แปลจบครบ 100%, Crash, Abort, หรือ Error):
1. รอให้ดิสก์เขียนไฟล์ Checkpoint/CSV เสร็จสมบูรณ์ (5 วินาที)
2. บันทึกประวัติเวลาและสาเหตุลง logs/watchdog.log
3. สั่ง Windows Force Shutdown ทันที (`shutdown /s /f /t <grace>`) แม้จะมีโปรแกรมเปิดค้างอยู่ (Shut down Anyway)
   พร้อมช่วงเวลานับถอยหลัง (ค่าเริ่มต้น 60 วินาที ยกเลิกได้ด้วย `shutdown /a`)

รองรับการใช้งานสากล:
  python atf.py watchdog                        # เฝ้าดูโพรเซส translate ที่กำลังรันอยู่ (Shutdown ใน 60 วิเมื่อหยุด)
  python atf.py watchdog --grace 15             # นับถอยหลัง 15 วินาทีก่อน Shut down Anyway
  python atf.py watchdog --match prepare-profiles  # เฝ้าดูคำสั่ง ATF อื่นๆ
  python atf.py watchdog --pid 12345            # เฝ้าดูตาม PID ที่ระบุโดยตรง
  python atf.py watchdog --stall-minutes 90     # (ตัวเลือก) ปิดเครื่องด้วยหากไฟล์งานไม่อัปเดตเลยเกิน 90 นาที
  python atf.py watchdog --dry-run              # โหมดทดสอบ (ไม่ปิดเครื่องจริง)
"""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")

# คีย์เวิร์ดเริ่มต้นสำหรับจับโพรเซสแปล ATF (ไม่จับ bridge หรือตัว watchdog เอง)
DEFAULT_MATCH_PATTERNS = [
    "chatgpt_translator_runner.py",
    "atf.py translate",
]


def load_manifest() -> Dict[str, Any]:
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def get_watchdog_log_path(manifest: Dict[str, Any]) -> str:
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    logs_dir = os.path.join(tlas_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    return os.path.join(logs_dir, "watchdog.log")


def write_log(log_path: str, msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def query_windows_python_processes() -> List[Dict[str, Any]]:
    """ดึงรายการโพรเซส Python ทั้งหมดบน Windows ผ่าน CIM/PowerShell (รองรับ Windows 10/11 ทุกรุ่น)"""
    ps_cmd = (
        "Get-CimInstance Win32_Process -Filter \"Name LIKE 'python%.exe'\" "
        "| Select-Object ProcessId, ParentProcessId, Name, CommandLine "
        "| ConvertTo-Json -Compress"
    )
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        raw = (proc.stdout or "").strip()
        if not raw:
            return []
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return [p for p in parsed if isinstance(p, dict)]
        return []
    except Exception as ex:
        print(f"⚠️ [Watchdog] Warning querying Windows processes: {ex}", flush=True)
        return []


def is_pid_alive_windows(pid: int) -> bool:
    """ตรวจสอบว่า PID ที่ระบุยังทำงานอยู่หรือไม่"""
    ps_cmd = f"if (Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}"
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return "ALIVE" in (proc.stdout or "")
    except Exception:
        return False


def find_target_processes(
    match_patterns: List[str],
    explicit_pids: Optional[List[int]] = None,
) -> List[Dict[str, Any]]:
    """ค้นหาโพรเซสเป้าหมาย (ตัด PID ของตัว watchdog เองและโพรเซสแม่ที่เรียก watchdog ออกเสมอ)"""
    my_pid = os.getpid()
    my_ppid = os.getppid()
    procs = query_windows_python_processes()

    if explicit_pids:
        target_set = set(explicit_pids)
        matched = [p for p in procs if int(p.get("ProcessId", -1)) in target_set]
        # หาก PID ไม่ใช่ python.exe ให้เช็กตรงด้วย Get-Process
        found_ids = {int(p.get("ProcessId", -1)) for p in matched}
        for pid in explicit_pids:
            if pid not in found_ids and is_pid_alive_windows(pid):
                matched.append({"ProcessId": pid, "Name": "ExternalProcess", "CommandLine": f"PID {pid}"})
        return matched

    low_patterns = [pat.strip().lower() for pat in match_patterns if pat and pat.strip()]
    matched = []
    for p in procs:
        pid = int(p.get("ProcessId", -1))
        if pid in (my_pid, my_ppid):
            continue
        cmdline = str(p.get("CommandLine") or "")
        low_cmd = cmdline.lower()
        # ห้ามจับตัว watchdog เองหรือ bridge server
        if "atf_watchdog.py" in low_cmd or " watchdog" in low_cmd:
            continue
        if "chatgpt_bridge_server.py" in low_cmd or "atf.py bridge" in low_cmd:
            continue
        if any(pat in low_cmd for pat in low_patterns):
            matched.append(p)
    return matched


def get_latest_activity_mtime(manifest: Dict[str, Any]) -> float:
    """ตรวจเวลาแก้ไขล่าสุด (mtime) ของไฟล์ Enriched CSV / Checkpoint เพื่อตรวจอาการค้าง (ถ้าเปิดใช้ --stall-minutes)"""
    candidates = [
        manifest.get("output_enriched_csv"),
        manifest.get("output_processed_csv"),
        manifest.get("output_checkpoint_json"),
        manifest.get("output_plugins_csv"),
    ]
    tlas_dir = manifest.get("output_tlas_dir")
    if tlas_dir:
        candidates.extend([
            os.path.join(tlas_dir, "chatgpt_translation_checkpoint.json"),
            os.path.join(tlas_dir, "checkpoints", "profile_analysis_checkpoint.json"),
        ])
    latest = 0.0
    for p in candidates:
        if p and os.path.exists(p):
            try:
                mt = os.path.getmtime(p)
                if mt > latest:
                    latest = mt
            except Exception:
                pass
    return latest


def execute_force_shutdown(grace_seconds: int, reason: str, log_path: str, dry_run: bool = False) -> None:
    """สั่ง Windows Force Shutdown (/s /f /t <grace>) — ปิดเครื่องทุกกรณีแม้มีโปรแกรมค้างอยู่ (Shut down Anyway)"""
    grace = max(0, int(grace_seconds))
    comment = f"ATF Watchdog Auto-Shutdown: {reason}"
    cmd = ["shutdown", "/s", "/f", "/t", str(grace), "/c", comment]

    write_log(log_path, "=" * 72)
    write_log(log_path, f"🚨 [SHUTDOWN TRIGGERED] สาเหตุ: {reason}")
    write_log(log_path, f"🔌 คำสั่งที่จะรัน: {' '.join(cmd)}")
    if grace > 0:
        write_log(log_path, f"⏳ เครื่องจะปิดอัตโนมัติ (Shut down Anyway) ภายใน {grace} วินาที — หากต้องการยกเลิกให้พิมพ์: shutdown /a")
    write_log(log_path, "=" * 72)

    if dry_run:
        write_log(log_path, "🧪 [DRY-RUN MODE] ข้ามการสั่ง shutdown จริง (ระบบทำงานถูกต้อง 100%)")
        return

    # รอ 5 วินาทีให้ไฟล์ CSV / Checkpoint บนดิสก์ flush เสร็จสมบูรณ์ก่อนส่งคำสั่งปิดเครื่อง
    time.sleep(5.0)
    subprocess.run(cmd, check=False)


def run_watchdog(
    match_patterns: List[str],
    explicit_pids: Optional[List[int]] = None,
    poll_interval: int = 15,
    grace_seconds: int = 60,
    stall_minutes: int = 0,
    dry_run: bool = False,
) -> None:
    manifest = load_manifest()
    log_path = get_watchdog_log_path(manifest)

    print("=" * 80)
    print("   🐕 ATF PROCESS WATCHDOG & AUTO-SHUTDOWN GUARD (SHUT DOWN ANYWAY)   ")
    print("=" * 80)
    print(f"[*] Watch Targets    : {'PID ' + str(explicit_pids) if explicit_pids else match_patterns}")
    print(f"[*] Poll Interval    : ทุก {poll_interval} วินาที")
    print(f"[*] Shutdown Action  : shutdown /s /f /t {grace_seconds} (Force Shut down Anyway)")
    print(f"[*] Stall Guard      : {'ปิดอยู่ (รอจนโพรเซสหยุดจริงเท่านั้น)' if stall_minutes <= 0 else f'เปิด ({stall_minutes} นาทีที่ไฟล์งานไม่ขยับ)'}")
    print(f"[*] Mode             : {'DRY-RUN (ทดสอบ ไม่ปิดเครื่องจริง)' if dry_run else 'LIVE ARMED (พร้อมสั่งปิดเครื่องจริง!)'}")
    print(f"[*] Log File         : {log_path}")
    print("=" * 80 + "\n")

    initial_targets = find_target_processes(match_patterns, explicit_pids=explicit_pids)
    if not initial_targets:
        print("❌ [Not Found] ไม่พบโพรเซสงานแปลที่กำลังรันอยู่ในขณะนี้!")
        print("   👉 กรุณาตรวจสอบว่าได้รันคำสั่ง 'python atf.py translate' ค้างไว้ในอีกหน้าต่างแล้ว")
        print("   👉 หรือระบุคีย์เวิร์ด/PID เอง เช่น: python atf.py watchdog --match prepare-profiles หรือ --pid <PID>")
        if dry_run:
            print("\n🧪 [DRY-RUN] ทดสอบจำลองการยิงคำสั่ง Shutdown (ไม่ปิดเครื่องจริง):")
            execute_force_shutdown(grace_seconds, "Dry-run verification test", log_path, dry_run=True)
        return

    watched_pids: Set[int] = set()
    write_log(log_path, f"🐕 [ARMED] ตรวจพบโพรเซสเป้าหมาย {len(initial_targets)} ตัว กำลังเริ่มเฝ้าระวัง:")
    for p in initial_targets:
        pid = int(p["ProcessId"])
        watched_pids.add(pid)
        cmd_preview = str(p.get("CommandLine") or "")[:110]
        write_log(log_path, f"   - PID {pid:6d} ({p.get('Name')}): {cmd_preview}")

    print("\n💡 กด Ctrl+C ในหน้าต่างนี้ได้ทุกเมื่อหากต้องการยกเลิก Watchdog (จะไม่กระทบงานแปลที่รันอยู่)\n")

    if dry_run:
        write_log(log_path, "🧪 [DRY-RUN] ยืนยันการจับโพรเซสเป้าหมายสำเร็จ 100%! ทดสอบจำลองการยิง Shutdown:")
        execute_force_shutdown(grace_seconds, "Dry-run test on detected target process", log_path, dry_run=True)
        return

    last_file_mtime = get_latest_activity_mtime(manifest)
    last_activity_ts = time.time()
    heartbeat_counter = 0

    try:
        while True:
            time.sleep(max(3, poll_interval))
            alive_procs = find_target_processes(match_patterns, explicit_pids=explicit_pids)
            alive_pids = {int(p["ProcessId"]) for p in alive_procs}

            # 1. ตรวจว่าโพรเซสเป้าหมายทั้งหมดหยุดทำงานแล้วหรือไม่ (ทั้งจบงาน 100% หรือพังกลางทาง)
            if not alive_pids:
                reason = f"Watched process(es) {sorted(list(watched_pids))} stopped/exited (completed or terminated)."
                execute_force_shutdown(grace_seconds, reason, log_path, dry_run=False)
                return

            # อัปเดตชุด PID หากมีโพรเซสลูกที่เกิดใหม่
            watched_pids.update(alive_pids)

            # 2. ตรวจเวลาอัปเดตไฟล์ (สำหรับสถานะรายงาน และ Stall Guard หากเปิดใช้)
            cur_mtime = get_latest_activity_mtime(manifest)
            if cur_mtime > last_file_mtime:
                last_file_mtime = cur_mtime
                last_activity_ts = time.time()

            idle_mins = (time.time() - last_activity_ts) / 60.0
            if stall_minutes > 0 and idle_mins >= stall_minutes:
                reason = f"Output/Checkpoint file stalled with no updates for {idle_mins:.1f} minutes (>= {stall_minutes}m)."
                execute_force_shutdown(grace_seconds, reason, log_path, dry_run=False)
                return

            heartbeat_counter += 1
            # พิมพ์ Heartbeat ทุก ~2 นาทีให้เห็นว่า Watchdog ยังทำงานปกติ
            if heartbeat_counter == 1 or (heartbeat_counter * poll_interval) % 120 < poll_interval:
                ts = datetime.now().strftime("%H:%M:%S")
                print(
                    f"[{ts}] 💚 Watching {len(alive_pids)} active process(es) {sorted(list(alive_pids))} "
                    f"| Last file update: {idle_mins:.1f} min ago",
                    flush=True,
                )
    except KeyboardInterrupt:
        write_log(log_path, "🛑 [CANCELLED] ผู้ใช้ยกเลิก Watchdog ด้วยตนเอง (ไม่มีการปิดเครื่อง)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATF Universal Process Watchdog & Auto-Shutdown Guard (Windows)")
    parser.add_argument(
        "--match",
        action="append",
        default=None,
        help="Command-line substring(s) to watch (default: chatgpt_translator_runner.py & 'atf.py translate')",
    )
    parser.add_argument(
        "--pid",
        type=int,
        action="append",
        default=None,
        help="Specific Process ID(s) to watch directly",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=15,
        help="Polling interval in seconds (default: 15)",
    )
    parser.add_argument(
        "--grace",
        type=int,
        default=60,
        help="Shutdown countdown in seconds before Force Shut down Anyway (default: 60, cancel via 'shutdown /a')",
    )
    parser.add_argument(
        "--stall-minutes",
        type=int,
        default=0,
        help="Optional: force shutdown if output/checkpoint file does not update for N minutes (default: 0 = disabled)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Detect running process and simulate shutdown trigger without actually shutting down Windows",
    )
    args = parser.parse_args()

    patterns = args.match if args.match else list(DEFAULT_MATCH_PATTERNS)
    run_watchdog(
        match_patterns=patterns,
        explicit_pids=args.pid,
        poll_interval=args.interval,
        grace_seconds=args.grace,
        stall_minutes=args.stall_minutes,
        dry_run=args.dry_run,
    )
