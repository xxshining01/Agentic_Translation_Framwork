#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agentic Translation Framework (ATF) - Master Universal CLI (v6.0)
=================================================================
ระบบโครงร่างการแปลเกมและวิเคราะห์บริบทเกมอัตโนมัติสากล (Universal Game Localization Framework)

คำสั่งหลัก (Main Subcommands):
  0. setup              : ตั้งค่าพื้นที่ทำงาน ค้นหาเกม ไฟล์ต้นฉบับ และกำหนด project_manifest.json
  1. bridge             : เปิดสะพานเชื่อมต่อ ChatGPT Web Bridge (Port 5000 Daemon - อิสระจาก Pipeline)
  
  ขั้นตอนการเตรียมข้อมูลเกม (The 8 Preparation Stages):
  2. prepare-scenes     : [3a] สกัดฉากและความต่อเนื่องของ Event Flow สู่ scene_packets.json (Python)
  3. prepare-glossary   : [3b] สกัดชื่อตัวละคร ไอเทม สถานที่ สกิลจากฐานข้อมูลเกมสู่ tlas_glossary.json (Python)
  4. prepare-whitelist  : [3c] คัดกรองตัวละครสำคัญเข้าสู่ character_whitelist.json (ADR-035) (Python)
  4b. prepare-taxonomy  : [3h] สร้าง taxonomy.json ประจำเกมจากแม่แบบสากล (Python) — ต้องมาก่อน prepare-profiles
  5. prepare-profiles   : [3d] วิเคราะห์และสังเคราะห์ Character Profiles ผ่านบทพูดจริงด้วย ChatGPT (ChatGPT Bridge)
  6. prepare-matrix     : [3e] สร้างตารางสรรพนามคู่สนทนาและ Demographic Rules สู่ global_pronoun_matrix.json (Python)
  7. prepare-sfx-dic    : [3f] สกัด Onomatopoeia สู่ sfx_glossary.json และศัพท์เฉพาะสู่ dic_glossary.json (Python + LLM)
  8. prepare-table      : [3g] สร้างตารางแปล 10 มิติ (Conversational Triad) พร้อม Game Shielding (Python)
 10. prepare-all        : ทางลัดรันเตรียมข้อมูลทั้ง 9 ขั้นตอนต่อเนื่องกันอัตโนมัติ (3a -> 3h)

  การแปล ตรวจสอบ และแพตช์เกม:
 11. translate          : สั่งรันการแปลผ่าน ChatGPT Web Bridge (Unified Plugins + Dialogues)
 12. verify             : ตรวจสอบความถูกต้องและคุณภาพรอบด้าน 8 มิติ (8-Dimension LQA Audit)
 13. plugins            : สกัด (--extract) หรือฉีดคำแปล (--inject) ข้อความ UI ของ plugins.js
 14. export             : ส่งออกไฟล์ CSV แพตช์เกมฉบับสมบูรณ์พร้อมนำไปใช้งานในเกม
"""

import os
import sys
import json
import argparse
import subprocess
from typing import List, Dict, Any

for _stream in (sys.stdout, sys.stderr):  # console ที่ไม่ใช่ UTF-8 (เช่น cp932/cp874) พิมพ์ภาษาไทยไม่ได้
    if _stream and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

# กำหนด Root Directory
ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
TOOLS_DIR = os.path.join(ROOT_DIR, "src", "atf", "tools")
SRC_DIR = os.path.join(ROOT_DIR, "src")
if sys.path[:1] != [SRC_DIR]:  # src must come before this file's folder, or 'atf' resolves to atf.py itself
    sys.path.insert(0, SRC_DIR)


from atf.core.manifest_loader import get_manifest_path, load_manifest


def load_active_manifest() -> Dict[str, Any]:
    return load_manifest(ROOT_DIR)


_RUN_LOG = None  # ไฟล์ log ของคำสั่งนี้: ทุกอย่างที่แสดงบนจอ (รวมสคริปต์ย่อย) ถูกเขียนลงด้วย


class _Tee:
    def __init__(self, stream, log):
        self._stream, self._log = stream, log

    def write(self, text):
        self._stream.write(text)
        try:
            self._log.write(text)
        except Exception:
            pass
        return len(text)

    def flush(self):
        self._stream.flush()
        try:
            self._log.flush()
        except Exception:
            pass

    def __getattr__(self, name):
        return getattr(self._stream, name)


def start_run_log(logs_dir: str, cmd: str) -> str:
    """เก็บข้อความบนจอของคำสั่งนี้ลง <tlas>/logs/run_<คำสั่ง>_<เวลา>.log"""
    global _RUN_LOG
    import datetime
    os.makedirs(logs_dir, exist_ok=True)
    path = os.path.join(logs_dir, f"run_{cmd}_{datetime.datetime.now():%Y%m%d_%H%M%S}.log")
    _RUN_LOG = open(path, "a", encoding="utf-8", buffering=1)
    _RUN_LOG.write(f"# {datetime.datetime.now().isoformat(timespec='seconds')} | {' '.join(sys.argv)}\n")
    sys.stdout, sys.stderr = _Tee(sys.stdout, _RUN_LOG), _Tee(sys.stderr, _RUN_LOG)
    return path


def run_script(script_name: str, extra_args: List[str] = None) -> int:
    """รันสคริปต์ใน tools directory ผ่าน Python interpreter เดียวกัน"""
    script_path = os.path.join(TOOLS_DIR, script_name)
    if not os.path.exists(script_path):
        print(f"❌ ไม่พบสคริปต์: {script_path}")
        return 1
    
    cmd = [sys.executable, script_path]
    if extra_args:
        cmd.extend(extra_args)
    
    # ทุก Stage import แบบ `from atf...` ได้ และพิมพ์ภาษาไทย/ญี่ปุ่นบน Windows console ได้ (ADR-038 ขั้น 4)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env["PYTHONPATH"] = os.pathsep.join(p for p in (SRC_DIR, env.get("PYTHONPATH", "")) if p)
    if _RUN_LOG is None:
        return subprocess.call(cmd, env=env)
    # ต่อท่อผลลัพธ์ของสคริปต์ย่อยผ่าน _Tee: ขึ้นจอเหมือนเดิมและลงไฟล์ log ด้วย (อ่านเป็นก้อน ไม่รอขึ้นบรรทัด จึงคง \r ของแถบความคืบหน้า)
    import codecs
    env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    try:
        while True:
            chunk = proc.stdout.read(4096)
            if not chunk:
                break
            sys.stdout.write(decoder.decode(chunk))
            sys.stdout.flush()
    except KeyboardInterrupt:
        proc.wait()
        raise
    return proc.wait()


def main():
    # รองรับ --manifest <path> ทั้งก่อนและหลัง subcommand โดยแยกออกล่วงหน้าและส่งต่อผ่าน ATF_MANIFEST_PATH
    pre_argv = []
    skip_next = False
    for idx_a, tok in enumerate(sys.argv[1:], start=1):
        if skip_next:
            skip_next = False
            continue
        if tok == "--manifest" and idx_a + 1 < len(sys.argv):
            os.environ["ATF_MANIFEST_PATH"] = sys.argv[idx_a + 1]
            skip_next = True
            continue
        if tok.startswith("--manifest="):
            os.environ["ATF_MANIFEST_PATH"] = tok.split("=", 1)[1]
            continue
        pre_argv.append(tok)

    parser = argparse.ArgumentParser(
        prog="python atf.py",
        description="🚀 Agentic Translation Framework (ATF) - Master Universal CLI (v6.0)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
ตัวอย่างการใช้งาน (Usage Examples):
  python atf.py setup                     # [0] ตั้งค่าพื้นที่ทำงานและไฟล์เริ่มต้น
  python atf.py bridge                    # [1] เปิดเซิร์ฟเวอร์เชื่อมต่อ ChatGPT Web Bridge (อิสระ)
  python atf.py prepare-all               # [2] เตรียมข้อมูลทั้ง 9 ขั้นตอนอัตโนมัติ (3a ถึง 3h)
  python atf.py translate --dry-run       # [3] ทดสอบจำลองการแปลออฟไลน์ 15 แถวแรก
  python atf.py translate                 # [4] รันแปลจริงทั้งปลั๊กอินและบทสนทนาจนจบเรื่อง
  python atf.py verify                    # [5] ตรวจสอบคุณภาพ LQA 8 มิติ (0 Violations Certified)
  python atf.py plugins --inject          # [6] ฉีดคำแปล UI กลับเข้า plugins.js ของเกม
  python atf.py export                    # [7] ส่งออกตารางแปลสำหรับนำไปแพตช์เกมจริง
"""
    )

    subparsers = parser.add_subparsers(dest="command", help="คำสั่งที่ต้องการทำงาน")

    # 0. setup
    subparsers.add_parser("setup", help="ตั้งค่าพื้นที่ทำงาน ค้นหาเกม ไฟล์ต้นฉบับ และกำหนด project_manifest.json")

    subparsers.add_parser("ui", help="เปิดหน้าต่างโปรแกรม (ไม่ต้องพิมพ์คำสั่ง) หรือดับเบิลคลิก ATF.bat")

    # 1. bridge
    subparsers.add_parser("bridge", help="เปิดเซิร์ฟเวอร์ ChatGPT Web Bridge (พอร์ต 8765 - อิสระจาก Pipeline)")

    # 3a. prepare-scenes
    subparsers.add_parser("prepare-scenes", help="[3a] สกัดฉากและชุด Dialogue สู่ scene_packets.json")

    # 3b. prepare-glossary
    subparsers.add_parser("prepare-glossary", help="[3b] สกัดชื่อตัวละคร ไอเทม สถานที่ สกิลจากฐานข้อมูลเกมจริง")
    subparsers.add_parser("translate-glossary", help="[AI] แปลชื่อตัวละคร สถานที่ และ UI ใน Glossary ผ่าน ChatGPT Web Bridge")
    subparsers.add_parser("prepare-aliases", help="[3b+] สแกนหาชื่อเล่น ชื่อเต็ม ชื่อลากเสียง และตัวสะกดผิดของตัวละครอัตโนมัติ (alias_mapping.json)")

    # 3c. prepare-whitelist
    subparsers.add_parser("prepare-whitelist", help="[3c] คัดกรองตัวละครสำคัญเข้าสู่ character_whitelist.json (ADR-035)")

    # 3d. Two-Stage Decoupled Engine: prepare-triad & prepare-profiles
    subparsers.add_parser("prepare-triad", help="[3d-1] วิเคราะห์ Conversational Triad (Speaker, Listener, Third_Person) ตามฉากด้วย AI")
    subparsers.add_parser("prepare-profiles", help="[3d-2] สังเคราะห์ Character Profiles จากบทพูดจริงด้วย ChatGPT (รองรับ --dry-run, --max-lines N, --fresh)")
    subparsers.add_parser("enrich-profiles", help="[3d-3] สรุปคำอธิบายตัวละคร/ความสัมพันธ์ภาษาไทยอ่านง่าย + ตรวจเทียบ Description vs Keys (รองรับ --dry-run, --audit-only, --fresh, --char NAME)")

    # 3e. prepare-matrix
    subparsers.add_parser("prepare-matrix", help="[3e] สร้างตารางสรรพนามคู่สนทนาและ Demographic Pronoun Matrix")

    subparsers.add_parser("pronoun-report", help="นับการสลับสรรพนามในตารางแปล (อ่านอย่างเดียว ไม่เรียก AI) ใช้เทียบก่อน/หลังแปล")

    # 3f. prepare-sfx-dic
    subparsers.add_parser("prepare-sfx-dic", help="[3f] สกัด Onomatopoeia สู่ sfx_glossary และคำเฉพาะสู่ dic_glossary")

    # 3g. prepare-table
    subparsers.add_parser("prepare-table", help="[3g] สร้างตารางแปล 10 มิติ (Conversational Triad & Game Shielding)")
    subparsers.add_parser("clean-table", help="ล้างแถวคำแปลที่ผิดพลาด/ปนภาษาญี่ปุ่นออกจาก Enriched CSV ให้พร้อมสำหรับการแปลใหม่")

    # 3h. prepare-taxonomy
    subparsers.add_parser("prepare-taxonomy", help="[3h] สร้าง/อัปเกรด taxonomy.json ประจำเกมจากแม่แบบสากล (รันก่อน prepare-profiles)")

    # ทางลัดคำสั่งเตรียมข้อมูลเดิม (Aliases for backwards compatibility)
    subparsers.add_parser("scan", help="[Alias: 3c] สแกนรายชื่อตัวละคร (Character Whitelist)")
    subparsers.add_parser("glossary", help="[Alias: 3b] สกัด Master Glossary จากตัวเกมจริง")
    subparsers.add_parser("aliases", help="[Alias: 3b+] ค้นหาชื่อเล่น/ชื่อเต็ม/ตัวสะกดผิดของตัวละคร")
    subparsers.add_parser("packets", help="[Alias: 3a] สกัด Scene Packets")
    subparsers.add_parser("triad", help="[Alias: 3d-1] วิเคราะห์ Conversational Triad ตามฉาก")
    subparsers.add_parser("matrix", help="[Alias: 3e] สร้าง Demographic Pronoun Matrix")
    subparsers.add_parser("build-table", help="[Alias: 3g] สร้างตารางแปล 10 มิติ")

    # 10. prepare-all
    subparsers.add_parser("prepare-all", help="เตรียมข้อมูลเกมครบวงจรทั้ง 9 ขั้นตอน (3a -> 3h) อัตโนมัติ")

    # 11. translate
    parser_trans = subparsers.add_parser("translate", help="รันการแปลผ่าน ChatGPT Web Bridge")
    parser_trans.add_argument("--dry-run", action="store_true", help="จำลองการแปลออฟไลน์โดยไม่เรียก Bridge จริง")
    parser_trans.add_argument("--batches", type=int, default=0, help="จำนวน Batch ที่ต้องการรัน (0 = รันจนจบเรื่อง)")
    parser_trans.add_argument("--unified", action="store_true", help="แปล Plugins UI ก่อนแล้วตามด้วยบทสนทนา")
    parser_trans.add_argument("--reset-checkpoint", action="store_true", help="ล้าง Checkpoint เริ่มแปลใหม่ตั้งแต่แถว 0")
    parser_trans.add_argument("--skip-lqa", action="store_true", help="ข้ามการตรวจสอบ LQA อัตโนมัติ")

    # 12. verify
    subparsers.add_parser("verify", help="ตรวจสอบความสมบูรณ์และคุณภาพการแปล 8 มิติ (0 Violations Certified)")

    # 13. plugins
    parser_plugins = subparsers.add_parser("plugins", help="จัดการข้อความ UI ใน plugins.js")
    parser_plugins.add_argument("--extract", action="store_true", help="สกัดข้อความ UI จาก plugins.js ออกสู่ CSV")
    parser_plugins.add_argument("--inject", action="store_true", help="ฉีดคำแปลจาก CSV กลับเข้า plugins.js ของเกม")

    # 14. export
    subparsers.add_parser("rpgm", help="[RPGM Native] extract | inject | export-lang | package (.zip + ตัวถอน) — อ่าน/เขียน www/data/*.json เองแทน Translator++ (ADR-038)")
    parser_export = subparsers.add_parser("export", help="ส่งออกไฟล์ CSV ผลลัพธ์สำหรับแพตช์คืนเกม")
    parser_export.add_argument("--with-credits", "--credits", action="store_true", dest="with_credits", help="ฝังเครดิตและภาพปก Donate Splash ลงในแพ็กเกจ Mod (ใช้เมื่อพร้อมเผยแพร่)")
    parser_export.add_argument("--orig-dir", type=str, default=None, help="พาธโฟลเดอร์เกมต้นฉบับก่อนถอดสคริปต์ด้วย unren (สำหรับสร้าง Snapshot คืนค่าใน Uninstaller)")

    # 14b. snapshot
    parser_snapshot = subparsers.add_parser("snapshot", help="[Ren'Py Pre-Unren] บันทึกโครงสร้างไฟล์เกมต้นฉบับและ .rpyc ดั้งเดิมไว้ให้ Uninstaller คืนค่าได้เกลี้ยง 100%%")
    parser_snapshot.add_argument("--orig-dir", type=str, default=None, help="พาธโฟลเดอร์เกมต้นฉบับก่อน unren (ค่าเริ่มต้นใช้จาก manifest)")

    # 15. watchdog
    subparsers.add_parser("watchdog", help="เฝ้าดูโพรเซสงานแปล/ATF ที่กำลังรันอยู่ และสั่ง Force Shutdown (Shut down Anyway) ทันทีเมื่อหยุดทำงาน")

    # 16. images
    parser_images = subparsers.add_parser("images", help="สแกนภาพที่มีตัวอักษรในเกมออกมาแก้ใน Photoshop (--scan) และส่งกลับเข้าโหมดภาษาไทย (--push)")
    parser_images.add_argument("--scan", action="store_true", help="สแกนหาภาพที่มีตัวอักษรด้วย OCR และคัดลอกไปที่ output/images_for_photoshop/")
    parser_images.add_argument("--push", action="store_true", help="ส่งภาพที่แก้ใน Photoshop แล้วเข้าสู่ game/tl/<lang>/ (สลับภาษาอัตโนมัติ)")

    # 17. prepare-audit (Pre-SDK Ren'Py Displayable Audit, _() Wrapper & Language Switcher)
    parser_audit = subparsers.add_parser("prepare-audit", help="[Ren'Py Pre-SDK] ตรวจสอบ/ครอบ _(\"...\") และแทรกเมนูเปลี่ยนภาษาลง Preferences ก่อนสั่ง SDK Generate Translations")
    parser_audit.add_argument("--audit-only", action="store_true", help="ตรวจและสร้างรายงานอย่างเดียว โดยยังไม่แก้ไขไฟล์ .rpy")
    parser_audit.add_argument("--no-lang-menu", action="store_true", help="ข้ามการแทรกปุ่มเปลี่ยนภาษาลงใน screen preferences()")

    args, unknown = parser.parse_known_args(pre_argv)

    if not args.command:
        parser.print_help()
        sys.exit(0)

    cmd = args.command
    if cmd == "ui":
        sys.exit(run_script("atf_ui.py", unknown))
    manifest = load_active_manifest()
    engine = manifest.get("engine", "rpgm")
    if cmd != "setup":  # setup ถามค่าแบบโต้ตอบ และอาจยังไม่มี manifest
        _tlas = manifest.get("output_tlas_dir") or os.path.join(
            manifest.get("output_dir") or os.path.join(ROOT_DIR, "output"), "tlas"
        )
        print(f"📝 log ของคำสั่งนี้: {start_run_log(os.path.join(_tlas, 'logs'), cmd)}")

    # Universal Destructive Reset Guard (D-005):
    # Refuse --fresh / --reset-checkpoint on state-bearing stages without explicit written approval token
    # and append every command execution to an append-only audit log.
    _destructive_cmds = {"prepare-table", "build-table", "prepare-triad", "triad", "translate"}
    _has_destructive_flag = ("--fresh" in unknown) or bool(getattr(args, "reset_checkpoint", False))
    _approval_token = ""
    _filtered_unknown: List[str] = []
    _u_idx = 0
    while _u_idx < len(unknown):
        tok = unknown[_u_idx]
        if tok == "--approve-fresh" and _u_idx + 1 < len(unknown):
            _approval_token = str(unknown[_u_idx + 1]).strip()
            _u_idx += 2
            continue
        if tok.startswith("--approve-fresh="):
            _approval_token = tok.split("=", 1)[1].strip()
            _u_idx += 1
            continue
        _filtered_unknown.append(tok)
        _u_idx += 1
    unknown = _filtered_unknown

    def _append_command_audit(decision: str, reason: str = "") -> None:
        try:
            import datetime
            tlas_dir = manifest.get("output_tlas_dir") or os.path.join(
                manifest.get("output_dir") or os.path.join(ROOT_DIR, "output"), "tlas"
            )
            logs_dir = os.path.join(tlas_dir, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            audit_path = os.path.join(logs_dir, "atf_command_audit.jsonl")
            entry = {
                "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                "pid": os.getpid(),
                "command": cmd,
                "cmdline": list(sys.argv),
                "destructive_reset": bool(_has_destructive_flag),
                "approval_token": _approval_token,
                "decision": decision,
                "reason": reason,
            }
            with open(audit_path, "a", encoding="utf-8") as af:
                af.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass

    if cmd in _destructive_cmds and _has_destructive_flag:
        if not _approval_token:
            _append_command_audit("refused", "missing --approve-fresh approval token")
            print(
                f"\n🛑 [ATF Destructive-Reset Guard] คำสั่ง '{cmd}' พร้อม --fresh / --reset-checkpoint ถูกปฏิเสธ!\n"
                f"   ต้องระบุหลักฐานการอนุมัติอย่างชัดแจ้งผ่าน --approve-fresh <TICKET_OR_REASON> และสำรองไฟล์ก่อนทุกครั้ง\n"
                f"   (บันทึกเหตุการณ์ลง atf_command_audit.jsonl แล้ว)"
            )
            sys.exit(2)
        _append_command_audit("approved", f"explicit approval token '{_approval_token}'")
    elif cmd not in ("watchdog", "bridge"):
        _append_command_audit("allowed")

    if cmd not in ("watchdog", "bridge"):
        from atf.tools.watchdog_telemetry import (
            EXIT_CODE_API_BRIDGE_ERROR,
            classify_exception,
            format_exception_detail,
            read_runtime_status,
            report_command_finish,
            report_command_start,
        )
        report_command_start(cmd, sys.argv, pid=os.getpid())
        try:
            _dispatch_command(cmd, args, unknown, manifest, engine)
            st = read_runtime_status()
            if st.get("status") == "running":
                report_command_finish(status="completed", command=cmd)
        except SystemExit as se:
            code = se.code if isinstance(se.code, int) else (0 if se.code is None else 1)
            st = read_runtime_status()
            if code == 0:
                if st.get("status") == "running":
                    report_command_finish(status="completed", command=cmd)
            else:
                if st.get("status") not in ("api_bridge_error", "system_crash"):
                    cat = "api_bridge_error" if code == EXIT_CODE_API_BRIDGE_ERROR else "system_crash"
                    report_command_finish(
                        status=cat,
                        error_category=cat,
                        error_detail=f"Command '{cmd}' exited with code {code}",
                        command=cmd,
                    )
            raise
        except Exception as ex:
            cat = classify_exception(ex)
            report_command_finish(
                status=cat,
                error_category=cat,
                error_detail=format_exception_detail(ex),
                command=cmd,
            )
            raise
    else:
        _dispatch_command(cmd, args, unknown, manifest, engine)


def _dispatch_command(cmd: str, args: argparse.Namespace, unknown: List[str], manifest: Dict[str, Any], engine: str) -> None:

    # --- 0. SETUP ---
    if cmd == "setup":
        print("\n🔧 [ATF] กำลังเปิดเครื่องมือตั้งค่า Workspace & Manifest...")
        sys.exit(run_script("setup_project_paths.py", unknown))

    # --- 1. BRIDGE (INDEPENDENT) ---
    elif cmd == "bridge":
        print("\n🌐 [ATF] กำลังเริ่ม ChatGPT Web Bridge Server (พอร์ต 8765)...")
        print("💡 อย่าลืมเปิดแท็บ https://chatgpt.com และเปิดใช้งาน Tampermonkey Userscript")
        sys.exit(run_script("chatgpt_bridge_server.py", unknown))

    # --- 2. INDIVIDUAL PREPARATION STAGES (3a - 3h) ---
    elif cmd in ["prepare-scenes", "packets"]:
        print(f"\n🎬 [ATF Stage 3a - {engine.upper()}] กำลังสกัด Scene Packets และวิเคราะห์ Event Flow...")
        if engine == "renpy":
            from atf.renpy.pipeline import run_renpy_prepare_scenes
            run_renpy_prepare_scenes(manifest)
            sys.exit(0)
        sys.exit(run_script("extract_scene_packets.py", unknown))

    elif cmd in ["prepare-glossary", "glossary"]:
        print(f"\n📖 [ATF Stage 3b - {engine.upper()}] กำลังสกัด Entity Master Glossary จากตัวเกมจริง...")
        if engine == "renpy":
            from atf.renpy.pipeline import run_renpy_prepare_glossary
            run_renpy_prepare_glossary(
                manifest,
                include_places_items=("--places-items" in unknown),
                offline=("--offline" in unknown),
                fresh=("--fresh" in unknown),
            )
            sys.exit(0)
        sys.exit(run_script("build_master_glossary.py", unknown))

    elif cmd in ["translate-glossary", "glossary-ai"]:
        print("\n🌐 [ATF Glossary AI] กำลังส่งคำศัพท์และชื่อเฉพาะไปแปลผ่าน ChatGPT Web Bridge...")
        sys.exit(run_script("translate_master_glossary.py", unknown))

    elif cmd in ["prepare-aliases", "aliases"]:
        print("\n🏷️ [ATF Alias Discovery] กำลังสแกนหาชื่อเล่น ชื่อเต็ม และตัวสะกดผิดของตัวละครทั้งเกม...")
        sys.exit(run_script("discover_character_aliases.py", unknown))

    elif cmd in ["prepare-whitelist", "scan"]:
        print("\n👥 [ATF Stage 3c] กำลังวิเคราะห์และคัดกรอง Character Whitelist (ADR-035)...")
        sys.exit(run_script("build_character_whitelist.py", unknown))

    elif cmd in ["prepare-triad", "triad"]:
        print("\n🎭 [ATF Stage 3d-1] กำลังวิเคราะห์ Conversational Triad (Speaker, Listener, Third_Person) ตามฉาก...")
        sys.exit(run_script("resolve_scene_triad_ai.py", unknown))

    elif cmd == "prepare-profiles":
        print("\n🧠 [ATF Stage 3d-2] กำลังวิเคราะห์สังเคราะห์ Character Profiles ด้วย ChatGPT...")
        sys.exit(run_script("analyze_character_profiles.py", unknown))

    elif cmd == "enrich-profiles":
        print("\n📝 [ATF Stage 3d-3] กำลังสรุปคำอธิบายตัวละคร/ความสัมพันธ์ + ตรวจเทียบ Description vs Keys...")
        sys.exit(run_script("enrich_profile_bios.py", unknown))

    elif cmd in ["prepare-matrix", "matrix"]:
        print("\n⚖️ [ATF Stage 3e] กำลังสร้างตารางสรรพนามคู่สนทนาและ Demographic Matrix...")
        sys.exit(run_script("sync_profiles_and_matrix.py", unknown))

    elif cmd == "pronoun-report":
        sys.exit(run_script("pronoun_report.py", unknown))

    elif cmd == "prepare-sfx-dic":
        print("\n🔊 [ATF Stage 3f] กำลังสกัด Onomatopoeia และคำศัพท์เฉพาะ (SFX & Dic Glossary)...")
        sys.exit(run_script("extract_sfx_and_dic.py", unknown))

    elif cmd in ["prepare-table", "build-table"]:
        print(f"\n📊 [ATF Stage 3g - {engine.upper()}] กำลังประกอบตาราง 10 มิติ (Conversational Triad & Game Shielding)...")
        if engine == "renpy":
            from atf.renpy.pipeline import run_renpy_prepare_table
            run_renpy_prepare_table(manifest, fresh=("--fresh" in unknown))
            sys.exit(0)
        sys.exit(run_script("generate_enriched_localization_csv.py", unknown))

    elif cmd == "clean-table":
        print("\n🧹 [ATF Table Cleaner] กำลังทำความสะอาดตาราง Enriched CSV...")
        sys.exit(run_script("clean_enriched_table.py", unknown))

    elif cmd == "prepare-taxonomy":
        print("\n🏷️ [ATF Stage 3h] กำลังสร้างไฟล์ Taxonomy เฉพาะสำหรับเกมใหม่...")
        sys.exit(run_script("generate_game_taxonomy.py", unknown))

    # --- 10. PREPARE ALL (THE COMPLETE PREPARATION AUTOMATION) ---
    elif cmd == "prepare-all":
        print("\n" + "=" * 75)
        print(f"🚀 [ATF Universal Preparation Pipeline ({engine.upper()})]")
        print("   ระบบจะวิเคราะห์และเตรียมข้อมูลของเกมจริงอัตโนมัติครบทุกขั้นตอน")
        print("=" * 75)

        if engine == "renpy":
            from atf.renpy.pipeline import (
                run_renpy_prepare_scenes,
                run_renpy_prepare_glossary,
                run_renpy_prepare_table,
            )
            print("\n▶️ กำลังทำงาน: Stage 3a (Ren'Py Scene Packets)...")
            run_renpy_prepare_scenes(manifest)
            print("\n▶️ กำลังทำงาน: Stage 3b (Ren'Py Master Glossary)...")
            run_renpy_prepare_glossary(manifest)
            renpy_shared_stages = [
                ("Stage 3h: สร้าง Taxonomy ประจำเกม ก่อนสร้างโปรไฟล์ (generate_game_taxonomy.py)", "generate_game_taxonomy.py"),
                ("Stage 3d-1: วิเคราะห์ Conversational Triad ด้วย AI (resolve_scene_triad_ai.py)", "resolve_scene_triad_ai.py"),
                ("Stage 3c: คัดกรอง Character Whitelist หลัง Triad (build_character_whitelist.py)", "build_character_whitelist.py"),
                ("Stage 3d-2: สังเคราะห์ Character Profiles ด้วย AI (analyze_character_profiles.py)", "analyze_character_profiles.py"),
                ("Stage 3e: สร้างตารางสรรพนามคู่สนทนา (sync_profiles_and_matrix.py)", "sync_profiles_and_matrix.py"),
                ("Stage 3f: สกัด Onomatopoeia และ Dic Glossary (extract_sfx_and_dic.py)", "extract_sfx_and_dic.py"),
            ]
            for desc, script in renpy_shared_stages:
                print(f"\n▶️ กำลังทำงาน: {desc}...")
                ret = run_script(script)
                if ret != 0:
                    print(f"\n❌ ผิดพลาดในขั้นตอน: {desc} (Exit Code: {ret})")
                    sys.exit(ret)
            print("\n▶️ กำลังทำงาน: Stage 3g (Ren'Py 10-Column Localization Table)...")
            run_renpy_prepare_table(manifest)
            print("\n✅ [ATF Ren'Py Preparation Complete] เตรียมข้อมูลครบทุกขั้นตอน 100%!")
            sys.exit(0)

        stages = [
            ("Stage 3a: สกัดฉากและ Event Flow (extract_scene_packets.py)", "extract_scene_packets.py"),
            ("Stage 3b: สกัด Entity Master Glossary (build_master_glossary.py)", "build_master_glossary.py"),
            ("Stage 3h: สร้าง Taxonomy ประจำเกม ก่อนสร้างโปรไฟล์ (generate_game_taxonomy.py)", "generate_game_taxonomy.py"),
            ("Stage 3d-1: วิเคราะห์ Conversational Triad ด้วย AI (resolve_scene_triad_ai.py)", "resolve_scene_triad_ai.py"),
            ("Stage 3c: คัดกรอง Character Whitelist หลัง Triad (build_character_whitelist.py)", "build_character_whitelist.py"),
            ("Stage 3d-2: สังเคราะห์ Character Profiles ด้วย AI (analyze_character_profiles.py)", "analyze_character_profiles.py"),
            ("Stage 3e: สร้างตารางสรรพนามคู่สนทนา (sync_profiles_and_matrix.py)", "sync_profiles_and_matrix.py"),
            ("Stage 3f: สกัด Onomatopoeia และ Dic Glossary (extract_sfx_and_dic.py)", "extract_sfx_and_dic.py"),
            ("Stage 3g: ประกอบตารางแปล 10 มิติ (generate_enriched_localization_csv.py)", "generate_enriched_localization_csv.py"),
        ]

        for desc, script in stages:
            print(f"\n▶️ กำลังทำงาน: {desc}...")
            ret = run_script(script)
            if ret != 0:
                print(f"\n❌ ผิดพลาดในขั้นตอน: {desc} (Exit Code: {ret})")
                sys.exit(ret)

        print("\n" + "=" * 75)
        print("✅ [ATF Preparation Complete] เตรียมข้อมูลทั้ง 9 ขั้นตอนเสร็จสมบูรณ์ 100%!")
        print("💡 คุณสามารถเริ่มรันการแปลได้ทันที:")
        print("   1. หากยังไม่ได้เปิด Bridge ให้เปิด: python atf.py bridge  (ใน Terminal แยก)")
        print("   2. สั่งรันการแปล:                  python atf.py translate")
        print("=" * 75 + "\n")
        sys.exit(0)

    # --- 11. TRANSLATION RUNNER ---
    elif cmd == "translate":
        runner_args = []
        if args.dry_run:
            runner_args.append("--dry-run")
        if args.batches > 0:
            runner_args.extend(["--batches", str(args.batches)])
        if args.unified:
            runner_args.append("--unified")
        if args.reset_checkpoint:
            runner_args.append("--fresh")
        runner_args.extend(unknown)

        print("\n🤖 [ATF Translation Runner] เริ่มต้นระบบการแปลผ่าน ChatGPT Web Bridge...")
        sys.exit(run_script("chatgpt_translator_runner.py", runner_args))

    # --- 12. VERIFY ---
    elif cmd == "verify":
        print("\n🛡️ [ATF 8D LQA Engine] กำลังตรวจสอบความสมบูรณ์และคุณภาพการแปล 8 มิติ...")
        sys.exit(run_script("verify_localization_triad.py", unknown))

    # --- 13. PLUGINS ---
    elif cmd == "plugins":
        if args.extract:
            print("\n🧩 [ATF Plugins] กำลังสกัดข้อความ UI จาก plugins.js ออกสู่ CSV...")
            sys.exit(run_script("extract_plugin_texts.py", unknown))
        elif args.inject:
            print("\n🧩 [ATF Plugins] กำลังฉีดคำแปลจาก CSV กลับเข้าสู่ plugins.js ของเกม...")
            sys.exit(run_script("inject_plugin_texts.py", unknown))
        else:
            print("⚠️ กรุณาระบุ --extract (สกัดข้อความ) หรือ --inject (ฉีดคำแปล)")
            sys.exit(1)

    # --- 13b. RPGM NATIVE DATA LAYER ---
    elif cmd == "rpgm":
        sys.exit(run_script("rpgm_data.py", unknown))

    # --- 14. EXPORT ---
    elif cmd == "export":
        print(f"\n📦 [ATF Export - {engine.upper()}] กำลังส่งออกผลลัพธ์สำหรับแพตช์เกม...")
        if engine == "renpy":
            from atf.renpy.pipeline import run_renpy_export
            run_renpy_export(
                manifest,
                with_credits=getattr(args, "with_credits", False),
                orig_dir=getattr(args, "orig_dir", None),
            )
            sys.exit(0)
        sys.exit(run_script("export_final_game_patch_csv.py", unknown))

    # --- 14b. SNAPSHOT ---
    elif cmd == "snapshot":
        if engine != "renpy":
            print("ℹ️ คำสั่ง snapshot ใช้สำหรับโปรเจกต์ Ren'Py")
            sys.exit(0)
        from atf.renpy.mod_packager import snapshot_original_game
        orig_src = getattr(args, "orig_dir", None) or manifest.get("original_game_dir") or manifest.get("renpy_game_dir") or manifest.get("game_data_directory")
        out_dir = manifest.get("output_dir")
        if not orig_src or not out_dir:
            print("❌ ไม่พบพาธเกมต้นฉบับหรือ output_dir ใน manifest")
            sys.exit(1)
        snapshot_original_game(orig_src, out_dir)
        sys.exit(0)

    # --- 15. WATCHDOG ---
    elif cmd == "watchdog":
        sys.exit(run_script("atf_watchdog.py", unknown))

    # --- 16. IMAGES ---
    elif cmd == "images":
        if engine == "renpy":
            from atf.renpy.image_localizer import push_renpy_images, scan_renpy_images
            if args.scan:
                scan_renpy_images(manifest)
                sys.exit(0)
            elif args.push:
                push_renpy_images(manifest)
                sys.exit(0)
            else:
                print("⚠️ กรุณาระบุ --scan (สแกนภาพที่มีตัวอักษร) หรือ --push (ส่งภาพที่แก้แล้วเข้าโหมดภาษาไทย)")
                sys.exit(1)
        elif engine == "rpgm" and (args.scan or args.push):
            from atf.core.jsonio import load_json_safe
            from atf.rpgm.image_localizer import push_rpgm_images, scan_rpgm_images
            from atf.tools.rpgm_data import rules_path
            www_dir = os.path.dirname(os.path.abspath(manifest.get("game_data_directory") or ""))
            out_dir = manifest.get("output_dir") or ""
            rp = rules_path(manifest)
            lang = ((load_json_safe(rp) or {}).get("lang_table", {}) if rp else {}).get("lang", "th")
            if args.scan:
                done = scan_rpgm_images(www_dir, out_dir, lang)
                print(f"✅ ถอดภาพที่มีตัวอักษร {len(done)} ภาพ -> {os.path.join(out_dir, 'images_for_photoshop')}")
                for rel in done:
                    print(f"   - {rel}")
                print("👉 แก้ภาพแล้วบันทึกเป็น PNG ชื่อเดิม ขนาดเดิม จากนั้นรัน python atf.py images --push")
            else:
                done = push_rpgm_images(www_dir, out_dir, lang)
                print(f"✅ ส่งภาพที่แก้แล้ว {len(done)} ภาพ -> {os.path.join(out_dir, 'patch', 'www', 'img')} (ชื่อ *_{lang})")
                print("👉 รัน python atf.py rpgm export-lang เพื่อให้เกมสลับใช้ภาพนี้เมื่อเลือกภาษาไทย")
            sys.exit(0)
        else:
            print(f"ℹ️ สำหรับเอนจิน {engine.upper()} กรุณาใช้: python src/atf/tools/image_chat_localizer.py")
            sys.exit(0)

    # --- 17. PREPARE-AUDIT ---
    elif cmd == "prepare-audit":
        if engine == "renpy":
            from atf.renpy.display_auditor import audit_and_wrap_renpy_scripts
            g_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory")
            o_dir = manifest.get("output_dir")
            tl_dir = manifest.get("renpy_tl_dir")
            lang_name = os.path.basename(os.path.normpath(tl_dir)) if tl_dir else "Thai"
            audit_and_wrap_renpy_scripts(
                g_dir,
                out_dir=o_dir,
                wrap=(not args.audit_only),
                inject_lang_menu=(not args.no_lang_menu),
                lang_name=lang_name,
            )
            sys.exit(0)
        else:
            print(f"ℹ️ คำสั่ง prepare-audit ใช้สำหรับเอนจิน Ren'Py (ปัจจุบัน: {engine.upper()})")
            sys.exit(0)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
