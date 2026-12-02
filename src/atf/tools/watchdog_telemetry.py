#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Watchdog Telemetry & Runtime Status Module
==============================================
สื่อกลางบันทึกสถานะการทำงานจริงของคำสั่ง ATF (Universal Runtime Telemetry)
เพื่อให้ `atf_watchdog.py` ทราบเสมอว่า:
1. กำลังรันคำสั่งใดอยู่ (เช่น translate, prepare-triad, prepare-profiles) และคำสั่งเต็มสำหรับรันซ้ำ
2. ความคืบหน้าล่าสุด (progress_batches_done) เพื่อตรวจว่าหลัง Relaunch ไปต่อได้จริงหรือไม่
3. สาเหตุการหยุดทำงาน (completed / api_bridge_error / system_crash)
4. คำตอบล่าสุดที่ได้รับจาก Bridge/AI และรายละเอียด Error/Traceback สำหรับเขียน Incident Report
"""

import json
import os
import time
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")

# Exit code มาตรฐานสำหรับแยกประเภทการ Crash
EXIT_CODE_OK = 0
EXIT_CODE_SYSTEM_CRASH = 1
EXIT_CODE_API_BRIDGE_ERROR = 2

MAX_RESPONSE_CHARS = 15000
MAX_ERROR_CHARS = 8000

API_BRIDGE_ERROR_KEYWORDS = (
    "bridge",
    "chatgptcooldownerror",
    "safetyrefusalerror",
    "rate limit",
    "too many requests",
    "429",
    "cooldown",
    "usage limit",
    "usage cap",
    "send button blocked",
    "send button disabled",
    "connection refused",
    "winerror 10061",
    "8765",
    "httperror",
    "urlerror",
    "timeout",
    "timed out",
    "empty text from chatgpt",
    "could not parse valid json",
    "failed to extract valid json",
    "no-skip abort",
    "bridge call failed",
    "ล้มเหลวต่อเนื่อง",
)


def _load_manifest() -> Dict[str, Any]:
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def get_logs_dir(manifest: Optional[Dict[str, Any]] = None) -> str:
    if manifest is None:
        manifest = _load_manifest()
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    logs_dir = os.path.join(tlas_dir, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    return logs_dir


def get_status_file_path(manifest: Optional[Dict[str, Any]] = None) -> str:
    return os.path.join(get_logs_dir(manifest), "atf_runtime_status.json")


def _truncate(text: Optional[str], limit: int) -> str:
    if not text:
        return ""
    s = str(text)
    if len(s) <= limit:
        return s
    return s[:limit] + f"\n... [truncated {len(s) - limit:,} chars]"


def read_runtime_status(manifest: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    path = get_status_file_path(manifest)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_runtime_status(data: Dict[str, Any], manifest: Optional[Dict[str, Any]] = None) -> None:
    path = get_status_file_path(manifest)
    tmp_path = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass


def classify_exception(exc: BaseException) -> str:
    """จำแนก Exception ว่าเป็นปัญหา API/Bridge หรือปัญหาภายในระบบ"""
    exc_name = type(exc).__name__.lower()
    msg = str(exc).lower()
    combined = f"{exc_name} {msg}"
    if any(kw in combined for kw in API_BRIDGE_ERROR_KEYWORDS):
        return "api_bridge_error"
    return "system_crash"


def classify_text_error(text: str) -> str:
    """จำแนกข้อความ Error/Log ว่าเป็นปัญหา API/Bridge หรือปัญหาภายในระบบ"""
    low = (text or "").lower()
    if any(kw in low for kw in API_BRIDGE_ERROR_KEYWORDS):
        return "api_bridge_error"
    return "system_crash"


def report_command_start(
    command: str,
    cmdline: Optional[List[str]] = None,
    pid: Optional[int] = None,
) -> None:
    now_iso = datetime.now().isoformat(timespec="seconds")
    cur_pid = pid or os.getpid()
    data: Dict[str, Any] = {
        "run_id": f"{cur_pid}_{int(time.time())}",
        "command": command,
        "cmdline": cmdline or [],
        "pid": cur_pid,
        "status": "running",
        "progress_batches_done": 0,
        "last_batch_id": "",
        "last_progress_ts": 0.0,
        "last_response": "",
        "error_category": "",
        "error_detail": "",
        "started_at": now_iso,
        "updated_at": now_iso,
    }
    _write_runtime_status(data)


def report_progress(
    batches_done: Optional[int] = None,
    increment: bool = False,
    batch_id: Any = None,
    last_response: Optional[str] = None,
    command: Optional[str] = None,
) -> None:
    data = read_runtime_status()
    if not data:
        data = {
            "run_id": f"{os.getpid()}_{int(time.time())}",
            "command": command or "unknown",
            "cmdline": [],
            "pid": os.getpid(),
            "started_at": datetime.now().isoformat(timespec="seconds"),
        }
    if command and not data.get("command"):
        data["command"] = command
    data["status"] = "running"
    if batches_done is not None:
        data["progress_batches_done"] = int(batches_done)
    elif increment:
        data["progress_batches_done"] = int(data.get("progress_batches_done", 0)) + 1
    if batch_id is not None:
        data["last_batch_id"] = str(batch_id)
    data["last_progress_ts"] = time.time()
    if last_response is not None:
        data["last_response"] = _truncate(last_response, MAX_RESPONSE_CHARS)
    # เคลียร์ Error ชั่วคราวเมื่อ Batch ล่าสุดผ่านแล้ว
    data["error_category"] = ""
    data["error_detail"] = ""
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    _write_runtime_status(data)


def report_bridge_response(
    raw_response: Optional[str],
    batch_id: Any = None,
    command: Optional[str] = None,
) -> None:
    data = read_runtime_status()
    if not data:
        data = {
            "run_id": f"{os.getpid()}_{int(time.time())}",
            "command": command or "unknown",
            "cmdline": [],
            "pid": os.getpid(),
            "status": "running",
            "progress_batches_done": 0,
            "started_at": datetime.now().isoformat(timespec="seconds"),
        }
    if raw_response is not None:
        data["last_response"] = _truncate(raw_response, MAX_RESPONSE_CHARS)
    if batch_id is not None:
        data["last_batch_id"] = str(batch_id)
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    _write_runtime_status(data)


def report_command_finish(
    status: str = "completed",
    error_category: str = "",
    error_detail: str = "",
    last_response: Optional[str] = None,
    command: Optional[str] = None,
) -> None:
    data = read_runtime_status()
    if not data:
        data = {
            "run_id": f"{os.getpid()}_{int(time.time())}",
            "command": command or "unknown",
            "cmdline": [],
            "pid": os.getpid(),
            "progress_batches_done": 0,
            "started_at": datetime.now().isoformat(timespec="seconds"),
        }
    if command and not data.get("command"):
        data["command"] = command
    data["status"] = status
    data["error_category"] = error_category
    if error_detail:
        data["error_detail"] = _truncate(error_detail, MAX_ERROR_CHARS)
    if last_response is not None:
        data["last_response"] = _truncate(last_response, MAX_RESPONSE_CHARS)
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    _write_runtime_status(data)


def format_exception_detail(exc: BaseException) -> str:
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
