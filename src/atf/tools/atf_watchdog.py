#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Intelligent Process Watchdog & Auto-Recovery Guard (v2.0 - Windows)
=================================================================================
เฝ้าจับตาดูโพรเซสงาน ATF ที่กำลังรันอยู่ทุกคำสั่ง (translate, prepare-triad, prepare-profiles, ฯลฯ):
1. รู้เสมอว่ากำลังรันคำสั่งอะไรอยู่ (Auto-Detect Command + Arguments + Relaunch Command)
2. รู้สาเหตุการหยุดทำงานที่แท้จริง:
   - COMPLETED        : ทำงานเสร็จสมบูรณ์ -> สั่ง Force Shutdown (Shut down Anyway)
   - API_BRIDGE_ERROR : Crash เพราะ API Call Error / ปัญหา Bridge -> ลองรันคำสั่งเดิมซ้ำเพื่อ Resume ต่อจากจุดเดิม
                        - หากรับคำตอบกลับมาสมบูรณ์และไปต่อได้ใน Batch นั้น -> รีเซ็ตตัวนับ Retry เป็น 0 แล้วเฝ้าระวังต่อ
                        - หากลองส่งคำสั่งซ้ำครบ 3 ครั้งแล้วยังไม่ผ่าน -> บันทึกคำตอบล่าสุด + เขียน Incident Report -> Shut down Anyway
   - SYSTEM_CRASH     : Crash เพราะระบบมีปัญหา (โค้ด/ไฟล์/Crash อื่นๆ) -> บันทึกคำตอบล่าสุด + เขียน Incident Report -> Shut down Anyway ทันที

รองรับการใช้งานสากล:
  python atf.py watchdog                        # เฝ้าดูคำสั่ง ATF ที่กำลังรันอยู่โดยอัตโนมัติ
  python atf.py watchdog --grace 15             # นับถอยหลัง 15 วินาทีก่อน Shut down Anyway
  python atf.py watchdog --match prepare-triad  # เฝ้าดูเฉพาะคำสั่งที่ระบุ
  python atf.py watchdog --pid 12345            # เฝ้าดูตาม PID ที่ระบุโดยตรง
  python atf.py watchdog --max-retries 3        # จำนวนครั้งสูงสุดในการรันซ้ำเมื่อเจอ API/Bridge Error (ค่าเริ่มต้น: 3)
  python atf.py watchdog --dry-run              # โหมดทดสอบ (ไม่ปิดเครื่องจริง)
"""

import argparse
from collections import deque
from datetime import datetime
import json
import os
import shlex
import subprocess
import sys
import threading
import time
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.tools.watchdog_telemetry import (
    EXIT_CODE_API_BRIDGE_ERROR,
    classify_text_error,
    get_logs_dir,
    read_runtime_status,
    report_command_start,
)

from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)

# แมปชื่อสคริปต์ภายใน -> ชื่อคำสั่งมาตรฐานของ atf.py (Universal Command Detection)
SCRIPT_TO_ATF_COMMAND: Dict[str, str] = {
    "chatgpt_translator_runner.py": "translate",
    "resolve_scene_triad_ai.py": "prepare-triad",
    "analyze_character_profiles.py": "prepare-profiles",
    "enrich_profile_bios.py": "enrich-profiles",
    "translate_master_glossary.py": "translate-glossary",
    "extract_sfx_and_dic.py": "prepare-sfx-dic",
    "extract_scene_packets.py": "prepare-scenes",
    "build_master_glossary.py": "prepare-glossary",
    "discover_character_aliases.py": "prepare-aliases",
    "build_character_whitelist.py": "prepare-whitelist",
    "sync_profiles_and_matrix.py": "prepare-matrix",
    "generate_enriched_localization_csv.py": "prepare-table",
    "clean_enriched_table.py": "clean-table",
    "generate_game_taxonomy.py": "prepare-taxonomy",
    "verify_localization_triad.py": "verify",
    "export_final_game_patch_csv.py": "export",
    "extract_plugin_texts.py": "plugins --extract",
    "inject_plugin_texts.py": "plugins --inject",
    "setup_project_paths.py": "setup",
}

DEFAULT_MATCH_PATTERNS: List[str] = ["atf.py"] + list(SCRIPT_TO_ATF_COMMAND.keys())


from atf.core.manifest_loader import load_manifest


def get_watchdog_log_path(manifest: Dict[str, Any]) -> str:
    return os.path.join(get_logs_dir(manifest), "watchdog.log")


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
    """ดึงรายการโพรเซส Python ทั้งหมดบน Windows ผ่าน CIM/PowerShell"""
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
    """ค้นหาโพรเซสเป้าหมาย (ตัด PID ของตัว watchdog เอง, โพรเซสแม่ที่เรียก watchdog และ bridge server ออก)"""
    my_pid = os.getpid()
    my_ppid = os.getppid()
    procs = query_windows_python_processes()

    if explicit_pids:
        target_set = set(explicit_pids)
        matched = [p for p in procs if int(p.get("ProcessId", -1)) in target_set]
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
        if "atf_watchdog.py" in low_cmd or "watchdog_shutdown.py" in low_cmd or " watchdog" in low_cmd:
            continue
        if "chatgpt_bridge_server.py" in low_cmd or "atf.py bridge" in low_cmd:
            continue
        if any(pat in low_cmd for pat in low_patterns):
            matched.append(p)
    return matched


def _split_cmdline_windows(cmdline: str) -> List[str]:
    try:
        return shlex.split(cmdline, posix=False)
    except Exception:
        return cmdline.split()


def identify_command_and_relaunch(
    procs: List[Dict[str, Any]],
    telemetry: Dict[str, Any],
) -> Tuple[str, List[str]]:
    """
    วิเคราะห์ว่าโพรเซสที่กำลังเฝ้าดูอยู่คือคำสั่งอะไร (เช่น translate, prepare-triad)
    และสร้างคำสั่งเต็มสำหรับสั่งรันซ้ำ (Relaunch Command) เพื่อ Resume ต่อจากจุดเดิม
    """
    atf_py_path = os.path.join(WORKSPACE_ROOT, "atf.py")

    # 1. ลำดับความสำคัญสูงสุด: ตรวจจาก Process CommandLine จริง (Prefer parent `atf.py <cmd>`)
    for p in procs:
        cmdline = str(p.get("CommandLine") or "").strip()
        tokens = [t.strip('"').strip("'") for t in _split_cmdline_windows(cmdline)]
        for i, tok in enumerate(tokens):
            base = os.path.basename(tok).lower()
            if base == "atf.py" and i + 1 < len(tokens):
                subcmd = tokens[i + 1]
                extra_args = [a for a in tokens[i + 2:] if a not in ("--fresh", "--reset-checkpoint")]
                relaunch = [sys.executable, atf_py_path, subcmd] + extra_args
                return subcmd, relaunch

    # 2. กรณีรันสคริปต์ใน src/atf/tools/ โดยตรง
    for p in procs:
        cmdline = str(p.get("CommandLine") or "").strip()
        tokens = [t.strip('"').strip("'") for t in _split_cmdline_windows(cmdline)]
        for i, tok in enumerate(tokens):
            base = os.path.basename(tok).lower()
            if base in SCRIPT_TO_ATF_COMMAND:
                mapped_cmd = SCRIPT_TO_ATF_COMMAND[base]
                extra_args = [a for a in tokens[i + 1:] if a not in ("--fresh", "--reset-checkpoint")]
                if " " in mapped_cmd:
                    parts = mapped_cmd.split()
                    relaunch = [sys.executable, atf_py_path] + parts + extra_args
                else:
                    relaunch = [sys.executable, atf_py_path, mapped_cmd] + extra_args
                return mapped_cmd, relaunch

    # 3. Fallback จาก Telemetry ล่าสุดบนดิสก์
    tel_cmd = str(telemetry.get("command") or "").strip()
    tel_argv = telemetry.get("cmdline") or []
    if tel_cmd:
        extra_args: List[str] = []
        if isinstance(tel_argv, list) and len(tel_argv) >= 3:
            extra_args = [str(a) for a in tel_argv[2:] if str(a) not in ("--fresh", "--reset-checkpoint")]
        relaunch = [sys.executable, atf_py_path, tel_cmd] + extra_args
        return tel_cmd, relaunch

    return "unknown", []


def get_latest_activity_mtime(manifest: Dict[str, Any]) -> float:
    """ตรวจเวลาแก้ไขล่าสุด (mtime) ของไฟล์ Enriched CSV / Checkpoint เพื่อตรวจความคืบหน้า"""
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
            os.path.join(tlas_dir, "checkpoints", "triad_resolution_checkpoint.json"),
            os.path.join(tlas_dir, "checkpoints", "profile_analysis_checkpoint.json"),
            os.path.join(tlas_dir, "logs", "atf_runtime_status.json"),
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


def classify_stop_reason(
    exit_code: Optional[int],
    telemetry: Dict[str, Any],
    captured_tail: str = "",
) -> Tuple[str, str]:
    """
    วิเคราะห์สาเหตุการหยุดทำงานของโพรเซส:
    - 'completed'        : ทำงานเสร็จสมบูรณ์
    - 'api_bridge_error' : Crash เพราะ API Call Error / ปัญหาการรับส่งข้อมูลผ่าน Bridge
    - 'system_crash'     : Crash เพราะระบบมีปัญหา (โค้ด, ไฟล์, Exception ภายใน)
    """
    tel_status = str(telemetry.get("status") or "").strip().lower()
    tel_err = str(telemetry.get("error_detail") or "").strip()

    # 1. ตรวจจาก exit_code ที่ชัดเจนที่สุด (เมื่อ Watchdog เป็นผู้ Relaunch)
    if exit_code is not None:
        if exit_code == 0 and tel_status in ("", "completed", "running"):
            return "completed", "โพรเซสทำงานเสร็จสมบูรณ์ (Exit Code 0)"
        if exit_code == EXIT_CODE_API_BRIDGE_ERROR or tel_status == "api_bridge_error":
            detail = tel_err or f"API/Bridge error (Exit Code {exit_code})"
            return "api_bridge_error", detail
        if tel_status == "system_crash":
            return "system_crash", tel_err or f"System crash (Exit Code {exit_code})"
        combined = f"{tel_err}\n{captured_tail}"
        if classify_text_error(combined) == "api_bridge_error":
            return "api_bridge_error", tel_err or "ตรวจพบ API/Bridge Error ใน Output ของโพรเซส"
        return "system_crash", tel_err or f"โพรเซสหยุดทำงานผิดปกติ (Exit Code {exit_code})"

    # 2. กรณีเฝ้าดูโพรเซสภายนอก (ไม่ทราบ exit_code โดยตรง ต้องอ้างอิง Telemetry)
    if tel_status == "completed":
        return "completed", "โพรเซสทำงานเสร็จสมบูรณ์ตามสถานะ Telemetry"
    if tel_status == "api_bridge_error":
        return "api_bridge_error", tel_err or "Crash เพราะ API Call Error / Bridge Error"
    if tel_status == "system_crash":
        return "system_crash", tel_err or "Crash เพราะระบบภายในมีปัญหา"
    if tel_status == "running":
        return (
            "system_crash",
            "โพรเซสหยุดทำงาน/หายไปจากระบบขณะกำลังรันอยู่โดยไม่ได้บันทึกสถานะ Completed (Abnormal Termination)",
        )

    return "completed", "โพรเซสหยุดทำงาน (ไม่พบ Error Telemetry)"


def write_incident_report(
    manifest: Dict[str, Any],
    command_name: str,
    stop_reason: str,
    summary_reason: str,
    attempts_history: List[Dict[str, Any]],
    telemetry: Dict[str, Any],
    log_path: str,
) -> str:
    """เขียน Incident Report ฉบับสมบูรณ์ลงไฟล์ Markdown พร้อมผลคำตอบล่าสุดที่ได้รับ"""
    logs_dir = get_logs_dir(manifest)
    ts_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(logs_dir, f"watchdog_incident_{ts_slug}.md")

    last_response = str(telemetry.get("last_response") or "").strip()
    if not last_response and attempts_history:
        for att in reversed(attempts_history):
            if att.get("last_response"):
                last_response = str(att["last_response"]).strip()
                break

    lines: List[str] = [
        "# 🚨 ATF Watchdog Incident Report",
        "",
        f"- **เวลาที่เกิดเหตุ:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **คำสั่งที่กำลังรัน:** `{command_name}`",
        f"- **สาเหตุการหยุดทำงาน:** `{stop_reason}`",
        f"- **สรุปปัญหา:** {summary_reason}",
        f"- **ความคืบหน้าล่าสุด (Batches Done):** {telemetry.get('progress_batches_done', 0)} (Batch ล่าสุด: `{telemetry.get('last_batch_id', '-')}`)",
        "",
        "---",
        "",
        "## 📋 ประวัติการตรวจสอบและลองรันซ้ำ (Execution & Recovery Attempts)",
        "",
    ]

    if not attempts_history:
        lines.append("_ไม่มีการรันซ้ำ (หยุดทำงานทันทีตามนโยบาย)_")
    else:
        for idx, att in enumerate(attempts_history, start=1):
            lines.extend([
                f"### Attempt #{idx} ({att.get('timestamp', '-')})",
                f"- **ประเภท:** {att.get('kind', '-')}",
                f"- **Exit Code:** `{att.get('exit_code', 'N/A')}`",
                f"- **รายละเอียด Error:**",
                "```text",
                str(att.get("error_detail") or "(ไม่มีข้อความ Error)"),
                "```",
            ])
            if att.get("last_response"):
                lines.extend([
                    "- **คำตอบล่าสุดที่ได้รับในรอบนี้:**",
                    "```text",
                    str(att["last_response"]),
                    "```",
                ])
            if att.get("log_tail"):
                lines.extend([
                    "- **Output ท้ายสุดจาก Terminal:**",
                    "```text",
                    str(att["log_tail"]),
                    "```",
                ])
            lines.append("")

    lines.extend([
        "---",
        "",
        "## 💬 ผลคำตอบล่าสุดที่ได้รับจาก AI / Bridge (Last Captured Response)",
        "",
        "```text",
        last_response if last_response else "(ยังไม่ได้รับคำตอบจาก AI / Bridge ก่อนเกิดเหตุ)",
        "```",
        "",
    ])

    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        write_log(log_path, f"📝 [INCIDENT REPORT SAVED] บันทึกรายงานปัญหาไว้ที่: {report_path}")
    except Exception as ex:
        write_log(log_path, f"⚠️ ไม่สามารถเขียน Incident Report ได้: {ex}")

    return report_path


def execute_force_shutdown(grace_seconds: int, reason: str, log_path: str, dry_run: bool = False) -> None:
    """สั่ง Windows Force Shutdown (/s /f /t <grace>) — ปิดเครื่องทุกกรณีแม้มีโปรแกรมค้างอยู่ (Shut down Anyway)"""
    grace = max(0, int(grace_seconds))
    comment = f"ATF Watchdog Auto-Shutdown: {reason}"[:240]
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

    # รอ 5 วินาทีให้ไฟล์ CSV / Checkpoint / Report บนดิสก์ flush เสร็จสมบูรณ์ก่อนส่งคำสั่งปิดเครื่อง
    time.sleep(5.0)
    subprocess.run(cmd, check=False)


def _run_and_monitor_relaunch(
    relaunch_cmd: List[str],
    command_name: str,
    manifest: Dict[str, Any],
    log_path: str,
    poll_interval: int,
    progress_before: int,
    mtime_before: float,
    echo_prefix: str = "  [Worker] ",
) -> Tuple[int, bool, str, str]:
    """
    สั่งรันคำสั่งเดิมซ้ำผ่าน Popen และเฝ้าดูแบบเรียลไทม์:
    คืนค่า (exit_code, made_progress, log_tail, relaunch_log_path)
    """
    logs_dir = get_logs_dir(manifest)
    safe_cmd = command_name.replace(" ", "_").replace("-", "_")
    relaunch_log_path = os.path.join(logs_dir, f"watchdog_relaunch_{safe_cmd}.log")

    # ตั้งค่าเริ่มต้น Telemetry เผื่อสคริปต์ที่รันไม่ใช่ atf.py
    report_command_start(command_name, relaunch_cmd)

    tail_lines: Deque[str] = deque(maxlen=60)
    write_log(log_path, f"🔄 [RELAUNCH] กำลังรันคำสั่งเดิมซ้ำ: {' '.join(relaunch_cmd)}")

    proc = subprocess.Popen(
        relaunch_cmd,
        cwd=WORKSPACE_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    def _pump_output() -> None:
        try:
            with open(relaunch_log_path, "a", encoding="utf-8") as rf:
                rf.write(f"\n=== RELAUNCH AT {datetime.now().isoformat(timespec='seconds')} ===\n")
                if proc.stdout:
                    for line in proc.stdout:
                        clean_line = line.rstrip("\r\n")
                        tail_lines.append(clean_line)
                        rf.write(clean_line + "\n")
                        rf.flush()
                        print(f"{echo_prefix}{clean_line}", flush=True)
        except Exception:
            pass

    pump_thread = threading.Thread(target=_pump_output, daemon=True)
    pump_thread.start()

    made_progress = False
    cur_progress_baseline = progress_before
    cur_mtime_baseline = mtime_before

    while proc.poll() is None:
        time.sleep(max(2, min(poll_interval, 10)))
        tel = read_runtime_status(manifest)
        cur_prog = int(tel.get("progress_batches_done") or 0)
        cur_mtime = get_latest_activity_mtime(manifest)

        if cur_prog > cur_progress_baseline or (cur_prog == cur_progress_baseline and cur_mtime > cur_mtime_baseline + 1.0):
            if not made_progress:
                write_log(
                    log_path,
                    f"💚 [PROGRESS CONFIRMED] คำสั่ง '{command_name}' รับคำตอบสมบูรณ์และบันทึกงานต่อได้แล้ว! "
                    f"(Batches: {cur_progress_baseline} -> {cur_prog}) -> รีเซ็ตตัวนับ Retry เป็น 0",
                )
            made_progress = True
            cur_progress_baseline = cur_prog
            cur_mtime_baseline = cur_mtime

    pump_thread.join(timeout=5.0)
    exit_code = int(proc.returncode if proc.returncode is not None else 1)

    # ตรวจซ้ำอีกครั้งหลังโพรเซสจบ
    tel_end = read_runtime_status(manifest)
    if int(tel_end.get("progress_batches_done") or 0) > progress_before:
        made_progress = True

    return exit_code, made_progress, "\n".join(tail_lines), relaunch_log_path


def run_watchdog(
    match_patterns: List[str],
    explicit_pids: Optional[List[int]] = None,
    poll_interval: int = 15,
    grace_seconds: int = 60,
    stall_minutes: int = 0,
    max_retries: int = 3,
    dry_run: bool = False,
) -> None:
    manifest = load_manifest()
    log_path = get_watchdog_log_path(manifest)

    initial_targets = find_target_processes(match_patterns, explicit_pids=explicit_pids)
    telemetry = read_runtime_status(manifest)
    command_name, relaunch_cmd = identify_command_and_relaunch(initial_targets, telemetry)

    print("=" * 80)
    print("   🐕 ATF INTELLIGENT WATCHDOG & AUTO-RECOVERY GUARD (v2.0)   ")
    print("=" * 80)
    print(f"[*] Active Command   : {command_name}")
    print(f"[*] Relaunch Command : {' '.join(relaunch_cmd) if relaunch_cmd else '(ไม่ทราบคำสั่งรันซ้ำ)'}")
    print(f"[*] Watch Targets    : {'PID ' + str(explicit_pids) if explicit_pids else match_patterns}")
    print(f"[*] Poll Interval    : ทุก {poll_interval} วินาที")
    print(f"[*] API Retry Limit  : สูงสุด {max_retries} ครั้ง (รีเซ็ตเป็น 0 ทันทีเมื่อ Batch ถัดไปสำเร็จ)")
    print(f"[*] Shutdown Action  : shutdown /s /f /t {grace_seconds} (Force Shut down Anyway)")
    print(f"[*] Stall Guard      : {'ปิดอยู่' if stall_minutes <= 0 else f'เปิด ({stall_minutes} นาทีที่ไฟล์งานไม่ขยับ)'}")
    print(f"[*] Mode             : {'DRY-RUN (ทดสอบ ไม่ปิดเครื่องจริง)' if dry_run else 'LIVE ARMED (พร้อมปิดเครื่องจริง!)'}")
    print(f"[*] Log File         : {log_path}")
    print("=" * 80 + "\n")

    if not initial_targets:
        print("❌ [Not Found] ไม่พบโพรเซสงาน ATF ที่กำลังรันอยู่ในขณะนี้!")
        print("   👉 กรุณาตรวจสอบว่าได้รันคำสั่ง เช่น 'python atf.py translate' หรือ 'python atf.py prepare-triad' ค้างไว้แล้ว")
        if dry_run:
            print("\n🧪 [DRY-RUN] ทดสอบจำลองการยิงคำสั่ง Shutdown (ไม่ปิดเครื่องจริง):")
            execute_force_shutdown(grace_seconds, "Dry-run verification test", log_path, dry_run=True)
        return

    watched_pids: Set[int] = set()
    write_log(log_path, f"🐕 [ARMED] เฝ้าระวังคำสั่ง '{command_name}' ({len(initial_targets)} process):")
    for p in initial_targets:
        pid = int(p["ProcessId"])
        watched_pids.add(pid)
        cmd_preview = str(p.get("CommandLine") or "")[:120]
        write_log(log_path, f"   - PID {pid:6d} ({p.get('Name')}): {cmd_preview}")

    print("\n💡 กด Ctrl+C ในหน้าต่างนี้ได้ทุกเมื่อหากต้องการยกเลิก Watchdog (จะไม่กระทบงานที่รันอยู่)\n")

    if dry_run:
        write_log(log_path, f"🧪 [DRY-RUN] ตรวจจับคำสั่ง '{command_name}' สำเร็จ 100%! ทดสอบจำลอง Shutdown:")
        execute_force_shutdown(grace_seconds, f"Dry-run test on '{command_name}'", log_path, dry_run=True)
        return

    last_file_mtime = get_latest_activity_mtime(manifest)
    last_activity_ts = time.time()
    heartbeat_counter = 0
    relaunch_failures = 0
    attempts_history: List[Dict[str, Any]] = []

    try:
        # 1. ลูปเฝ้าระวังโพรเซสเดิมที่เปิดอยู่ก่อนหน้า
        while True:
            time.sleep(max(3, poll_interval))
            alive_procs = find_target_processes(match_patterns, explicit_pids=explicit_pids)
            alive_pids = {int(p["ProcessId"]) for p in alive_procs}

            if not alive_pids:
                break

            watched_pids.update(alive_pids)
            telemetry = read_runtime_status(manifest)
            if telemetry.get("command") and command_name == "unknown":
                command_name, relaunch_cmd = identify_command_and_relaunch(alive_procs, telemetry)

            cur_mtime = get_latest_activity_mtime(manifest)
            if cur_mtime > last_file_mtime:
                last_file_mtime = cur_mtime
                last_activity_ts = time.time()

            idle_mins = (time.time() - last_activity_ts) / 60.0
            if stall_minutes > 0 and idle_mins >= stall_minutes:
                reason = f"[{command_name}] Output/Checkpoint stalled for {idle_mins:.1f}m (>= {stall_minutes}m)."
                write_incident_report(manifest, command_name, "SYSTEM_CRASH", reason, attempts_history, telemetry, log_path)
                execute_force_shutdown(grace_seconds, reason, log_path, dry_run=dry_run)
                return

            heartbeat_counter += 1
            if heartbeat_counter == 1 or (heartbeat_counter * poll_interval) % 120 < poll_interval:
                ts = datetime.now().strftime("%H:%M:%S")
                batches_done = telemetry.get("progress_batches_done", 0)
                print(
                    f"[{ts}] 💚 Watching '{command_name}' | PIDs: {sorted(list(alive_pids))} "
                    f"| Batches: {batches_done} | Retries: {relaunch_failures}/{max_retries} "
                    f"| Last update: {idle_mins:.1f}m ago",
                    flush=True,
                )

        # 2. โพรเซสหลักหยุดทำงานแล้ว -> ตรวจสาเหตุที่แท้จริงและตัดสินใจ Recovery / Shutdown
        time.sleep(2.0)  # รอ Telemetry/Checkpoint flush สั้นๆ
        telemetry = read_runtime_status(manifest)
        stop_reason, stop_detail = classify_stop_reason(exit_code=None, telemetry=telemetry)
        write_log(log_path, f"🛑 [STOPPED] คำสั่ง '{command_name}' หยุดทำงาน | สาเหตุ: {stop_reason.upper()} | {stop_detail}")

        if stop_reason == "completed":
            execute_force_shutdown(grace_seconds, f"Command '{command_name}' completed 100%", log_path, dry_run=dry_run)
            return

        if stop_reason == "system_crash":
            attempts_history.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "kind": "Initial Process Crash (System Error)",
                "exit_code": "N/A",
                "error_detail": stop_detail,
                "last_response": telemetry.get("last_response", ""),
            })
            write_incident_report(manifest, command_name, "SYSTEM_CRASH", stop_detail, attempts_history, telemetry, log_path)
            execute_force_shutdown(grace_seconds, f"System crash in '{command_name}'", log_path, dry_run=dry_run)
            return

        # 3. กรณี API_BRIDGE_ERROR -> เข้าสู่ลูป Auto-Relaunch สูงสุด max_retries ครั้ง
        attempts_history.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "kind": "Initial Process Crash (API / Bridge Error)",
            "exit_code": "N/A",
            "error_detail": stop_detail,
            "last_response": telemetry.get("last_response", ""),
        })

        if not relaunch_cmd:
            msg = f"ไม่สามารถสร้างคำสั่ง Relaunch สำหรับ '{command_name}' ได้"
            write_incident_report(manifest, command_name, "API_BRIDGE_ERROR", msg, attempts_history, telemetry, log_path)
            execute_force_shutdown(grace_seconds, msg, log_path, dry_run=dry_run)
            return

        while relaunch_failures < max_retries:
            attempt_no = relaunch_failures + 1
            write_log(log_path, f"🛠️ [AUTO-RECOVERY {attempt_no}/{max_retries}] เตรียมสั่งรัน '{command_name}' ใหม่ใน 5 วินาที...")
            time.sleep(5.0)

            prog_before = int(telemetry.get("progress_batches_done") or 0)
            mtime_before = get_latest_activity_mtime(manifest)

            exit_code, made_progress, log_tail, _ = _run_and_monitor_relaunch(
                relaunch_cmd=relaunch_cmd,
                command_name=command_name,
                manifest=manifest,
                log_path=log_path,
                poll_interval=poll_interval,
                progress_before=prog_before,
                mtime_before=mtime_before,
            )

            if made_progress:
                relaunch_failures = 0

            telemetry = read_runtime_status(manifest)
            r_reason, r_detail = classify_stop_reason(exit_code=exit_code, telemetry=telemetry, captured_tail=log_tail)
            write_log(log_path, f"📊 [RELAUNCH RESULT] Exit={exit_code} | MadeProgress={made_progress} | Reason={r_reason.upper()}")

            if r_reason == "completed":
                execute_force_shutdown(
                    grace_seconds,
                    f"Command '{command_name}' completed 100% after recovery",
                    log_path,
                    dry_run=dry_run,
                )
                return

            if r_reason == "system_crash":
                attempts_history.append({
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "kind": f"Relaunch #{attempt_no} -> System Crash",
                    "exit_code": exit_code,
                    "error_detail": r_detail,
                    "last_response": telemetry.get("last_response", ""),
                    "log_tail": log_tail,
                })
                write_incident_report(
                    manifest, command_name, "SYSTEM_CRASH", r_detail, attempts_history, telemetry, log_path
                )
                execute_force_shutdown(
                    grace_seconds,
                    f"System crash in '{command_name}' during recovery",
                    log_path,
                    dry_run=dry_run,
                )
                return

            # API_BRIDGE_ERROR อีกครั้ง
            if not made_progress:
                relaunch_failures += 1
            else:
                # ไปต่อได้แล้วอย่างน้อย 1 Batch ก่อนจะไปเจอ Error ใน Batch ใหม่ -> นับเป็นความล้มเหลวรอบใหม่ครั้งที่ 1
                relaunch_failures = 1

            attempts_history.append({
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "kind": f"Relaunch Failure ({relaunch_failures}/{max_retries})",
                "exit_code": exit_code,
                "error_detail": r_detail,
                "last_response": telemetry.get("last_response", ""),
                "log_tail": log_tail,
            })

            if relaunch_failures >= max_retries:
                summary = (
                    f"คำสั่ง '{command_name}' ล้มเหลวจาก API/Bridge Error ต่อเนื่องครบ {max_retries} ครั้ง "
                    f"(ไม่สามารถรับคำตอบสมบูรณ์เพื่อไปต่อได้)"
                )
                write_log(log_path, f"🚨 [MAX RETRIES REACHED] {summary}")
                write_incident_report(
                    manifest, command_name, "API_BRIDGE_ERROR (3/3 FAILED)", summary, attempts_history, telemetry, log_path
                )
                execute_force_shutdown(grace_seconds, summary, log_path, dry_run=dry_run)
                return

    except KeyboardInterrupt:
        write_log(log_path, "🛑 [CANCELLED] ผู้ใช้ยกเลิก Watchdog ด้วยตนเอง (ไม่มีการปิดเครื่อง)")


def parse_step(text: str) -> List[str]:
    """One step of --run: a JSON list (from the UI, paths with spaces stay whole) or a plain 'translate --batches 5'."""
    text = (text or "").strip()
    return [str(a) for a in json.loads(text)] if text.startswith("[") else text.split()


def run_supervised(steps: List[List[str]], resume: bool, shutdown: bool, max_retries: int = 3,
                   grace_seconds: int = 60, poll_interval: int = 15, dry_run: bool = False) -> int:
    """Start the ATF commands itself, one after another, with two independent policies:
    resume   - an API/Bridge crash relaunches the same command (it continues from its checkpoint), up to max_retries
               failures in a row; a relaunch that saved new work resets the count.
    shutdown - power off when the run ends (all steps done, or given up), so the machine does not stay on.
    A later step starts only after the previous one completed (room for 'then run the next stage')."""
    manifest = load_manifest()
    log_path = get_watchdog_log_path(manifest)
    write_log(log_path, f"🐕 [SUPERVISE] steps={[' '.join(s) for s in steps]} | resume={resume} | shutdown={shutdown}")
    outcome, detail = "completed", "ทุกขั้นเสร็จ"
    for step in steps:
        name = step[0] if step else "unknown"
        cmd = [sys.executable, os.path.join(WORKSPACE_ROOT, "atf.py"), *step]
        failures, history = 0, []
        while True:
            tel = read_runtime_status(manifest)
            code, progressed, tail, _ = _run_and_monitor_relaunch(
                cmd, name, manifest, log_path, poll_interval,
                int(tel.get("progress_batches_done") or 0), get_latest_activity_mtime(manifest), echo_prefix="")
            tel = read_runtime_status(manifest)
            reason, why = classify_stop_reason(exit_code=code, telemetry=tel, captured_tail=tail)
            write_log(log_path, f"📊 [{name}] exit={code} progressed={progressed} reason={reason.upper()} | {why}")
            if reason == "completed":
                break
            history.append({"timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "kind": reason,
                            "exit_code": code, "error_detail": why, "last_response": tel.get("last_response", ""), "log_tail": tail})
            failures = 1 if progressed else failures + 1
            if resume and reason == "api_bridge_error" and failures < max_retries:
                write_log(log_path, f"🛠️ [AUTO-RESUME {failures}/{max_retries}] รัน '{name}' ต่อจากจุดเดิมใน 5 วินาที...")
                time.sleep(5.0)
                continue
            write_incident_report(manifest, name, reason.upper(), why, history, tel, log_path)
            outcome, detail = reason, f"'{name}' หยุด: {why}"
            break
        if outcome != "completed":
            break
    write_log(log_path, f"🏁 [END] {outcome.upper()} | {detail}")
    if shutdown:
        execute_force_shutdown(grace_seconds, detail, log_path, dry_run=dry_run)
    return 0 if outcome == "completed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATF Universal Intelligent Watchdog & Auto-Recovery Guard (Windows)")
    parser.add_argument(
        "--match",
        action="append",
        default=None,
        help="Command-line substring(s) to watch (default: all ATF commands)",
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
        "--max-retries",
        type=int,
        default=3,
        help="Max consecutive relaunch attempts on API/Bridge error before writing report & shutting down (default: 3)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Detect running process and simulate shutdown trigger without actually shutting down Windows",
    )
    parser.add_argument("--run", action="append", default=None,
                        help="Start and supervise this ATF command (repeat for steps run in order); JSON list or plain text")
    parser.add_argument("--resume", action="store_true", help="With --run: relaunch on API/Bridge crash to continue from the checkpoint")
    parser.add_argument("--shutdown", action="store_true", help="With --run: power off when the run ends")
    args = parser.parse_args()

    if args.run:
        sys.exit(run_supervised([parse_step(r) for r in args.run], args.resume, args.shutdown, args.max_retries,
                                args.grace, args.interval, args.dry_run))

    patterns = args.match if args.match else list(DEFAULT_MATCH_PATTERNS)
    run_watchdog(
        match_patterns=patterns,
        explicit_pids=args.pid,
        poll_interval=args.interval,
        grace_seconds=args.grace,
        stall_minutes=args.stall_minutes,
        max_retries=args.max_retries,
        dry_run=args.dry_run,
    )
