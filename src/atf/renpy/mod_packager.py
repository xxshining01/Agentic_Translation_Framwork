#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Ren'Py Mod Packager, Donate Splash Embedder & Self-Deleting Uninstaller
====================================================================================
สร้างแพ็กเกจ Mod สำเร็จรูปลงใน `<output_dir>/` โดยไม่บังคับแก้ไฟล์เกมต้นฉบับโดยตรง:
1. รวบรวมไฟล์แปลภาษา (`game/tl/<lang>/...`) และไฟล์สคริปต์ที่แก้ไขตั้งแต่ `prepare-audit`
   ลงใน `<output_dir>/mod_package/`
2. ฝังสคริปต์ Donate Splash (แสดง `CoffeeMe_Donation.jpg` พร้อมแถบ Loading 5 วินาที;
   ปิดก่อนครบ 5 วิ = ไม่ออกเข้าเกม; ครบ 5 วิ = คลิก/กดปุ่มใดก็ได้/Close เพื่อเข้าสู่เกม)
   ลงใน `game/options.rpy` โดยตรง (ไม่แยกไฟล์สคริปต์เดี่ยว)
3. คอมไพล์ `uninstaller.exe` (ฝัง Backup ต้นฉบับก่อน `prepare-audit` ไว้ภายในผ่าน PyInstaller)
   สำหรับลบ Mod ทั้งหมด, คืนค่าไฟล์เกมเดิม, ลบตัวเองทิ้ง, และไม่ลบไฟล์ `.zip`
4. บีบอัดทุกอย่างเป็น `<GameName>_thai_mod (by Kotoba Works).zip`
"""

import json
import os
import re
import shutil
from typing import Any, Dict, List, Optional

from atf.core.mod_zip import build_uninstaller, zip_folder

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
DONATE_MARKER_START = "# [ATF_DONATE_SPLASH_START]"
DONATE_MARKER_END = "# [ATF_DONATE_SPLASH_END]"

UNINSTALLER_SOURCE_TEMPLATE = r'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ATF Thai Mod Uninstaller (Self-Contained & Self-Deleting)"""
import ctypes
import json
import os
import shutil
import subprocess
import sys


def msgbox(title: str, text: str, flags: int = 0x40) -> int:
    return ctypes.windll.user32.MessageBoxW(0, text, title, flags)


def main() -> None:
    if getattr(sys, "frozen", False):
        bundle_root = os.path.join(sys._MEIPASS, "restore_bundle")
        exe_path = os.path.abspath(sys.executable)
    else:
        bundle_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "restore_bundle")
        exe_path = os.path.abspath(__file__)

    game_root = os.path.dirname(exe_path)
    if os.path.basename(game_root).lower() == "game" and not os.path.isdir(os.path.join(game_root, "game")):
        game_root = os.path.dirname(game_root)
    manifest_path = os.path.join(bundle_root, "restore_manifest.json")
    if not os.path.exists(manifest_path):
        msgbox("ATF Uninstaller Error", "ไม่พบข้อมูล restore_manifest.json สำหรับถอนการติดตั้ง Mod", 0x10)
        return

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    game_name = manifest.get("game_name", "Game")
    ans = msgbox(
        f"Uninstall Thai Mod - {game_name}",
        f"ต้องการถอนการติดตั้ง Thai Mod ของเกม {game_name} และคืนค่าไฟล์ต้นฉบับทั้งหมดหรือไม่?\n"
        f"(ไฟล์ .zip ในโฟลเดอร์เกมจะไม่ถูกลบ)",
        0x04 | 0x20,  # MB_YESNO | MB_ICONQUESTION
    )
    if ans != 6:  # IDYES
        return

    def _force_writable(p: str) -> None:
        try:
            if os.path.exists(p):
                os.chmod(p, 0o666)
        except Exception:
            pass

    def _remove_empty_parents(path_item: str, stop_at: str) -> None:
        cur = os.path.dirname(os.path.abspath(path_item))
        stop_abs = os.path.abspath(stop_at)
        while cur.startswith(stop_abs) and cur != stop_abs:
            try:
                if os.path.isdir(cur) and not os.listdir(cur):
                    os.rmdir(cur)
                    cur = os.path.dirname(cur)
                else:
                    break
            except Exception:
                break

    deleted_count = 0
    restored_count = 0
    errors = []

    # 1. ลบโฟลเดอร์และไฟล์ที่ Mod เพิ่มเข้ามา (ไม่แตะไฟล์ .zip)
    for rel_dir in manifest.get("added_dirs", []):
        target_d = os.path.join(game_root, rel_dir.replace("/", os.sep))
        if os.path.isdir(target_d):
            try:
                shutil.rmtree(target_d)
                deleted_count += 1
                _remove_empty_parents(target_d, game_root)
            except Exception as exc:
                errors.append(f"{rel_dir}: {exc}")

    for rel_file in manifest.get("added_files", []):
        if rel_file.lower().endswith(".zip"):
            continue
        target_f = os.path.join(game_root, rel_file.replace("/", os.sep))
        if os.path.exists(target_f):
            try:
                _force_writable(target_f)
                os.remove(target_f)
                deleted_count += 1
                _remove_empty_parents(target_f, game_root)
            except Exception as exc:
                errors.append(f"{rel_file}: {exc}")
        # ลบ .rpyc ของไฟล์ Mod ถ้ามี
        if target_f.lower().endswith(".rpy"):
            rpyc_p = target_f + "c"
            if os.path.exists(rpyc_p):
                try:
                    _force_writable(rpyc_p)
                    os.remove(rpyc_p)
                    deleted_count += 1
                except Exception:
                    pass

    # 2. คืนค่าไฟล์ต้นฉบับที่ถูกแก้ไขกลับไปเป็นสภาพก่อน prepare-audit
    backups_dir = os.path.join(bundle_root, "originals")
    for item in manifest.get("modified_files", []):
        rel_path = item["rel_path"]
        bak_name = item["backup_name"]
        src_bak = os.path.join(backups_dir, bak_name)
        dst_file = os.path.join(game_root, rel_path.replace("/", os.sep))
        if os.path.exists(src_bak):
            try:
                os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                _force_writable(dst_file)
                shutil.copy2(src_bak, dst_file)
                restored_count += 1
            except Exception as exc:
                errors.append(f"restore {rel_path}: {exc}")
            if dst_file.lower().endswith(".rpy"):
                rpyc_p = dst_file + "c"
                if os.path.exists(rpyc_p):
                    try:
                        _force_writable(rpyc_p)
                        os.remove(rpyc_p)
                    except Exception:
                        pass
        else:
            errors.append(f"missing backup: {bak_name}")

    # 2b. ล้าง Ren'Py bytecode/screen cache (*.rpyb) เพื่อให้เกมโหลดสคริปต์ต้นฉบับใหม่ทั้งหมด
    cache_dir = os.path.join(game_root, "game", "cache")
    if os.path.isdir(cache_dir):
        for fn_c in os.listdir(cache_dir):
            if fn_c.lower().endswith(".rpyb"):
                cp = os.path.join(cache_dir, fn_c)
                try:
                    _force_writable(cp)
                    os.remove(cp)
                except Exception:
                    pass

    if errors:
        msgbox(
            f"Uninstall Partial - {game_name}",
            f"คืนค่าไฟล์ {restored_count} ไฟล์ และลบไฟล์ Mod {deleted_count} รายการแล้ว แต่พบข้อผิดพลาด:\n"
            + "\n".join(errors[:10]),
            0x30,
        )
    else:
        msgbox(
            f"Uninstall Complete - {game_name}",
            f"ถอนการติดตั้ง Thai Mod และคืนค่าไฟล์ต้นฉบับเรียบร้อยแล้ว!\n"
            f"- ลบไฟล์/โฟลเดอร์ Mod: {deleted_count} รายการ\n"
            f"- คืนค่าไฟล์ต้นฉบับ: {restored_count} ไฟล์\n"
            f"โปรแกรมถอนการติดตั้งจะลบตัวเองออกจากโฟลเดอร์เกมทันที",
            0x40,
        )

    # 3. ลบตัวเองหลังโปรแกรมปิด: ส่งพาธผ่าน environment (รองรับชื่อโฟลเดอร์ทุกภาษา) และเลิกเองใน 60 วินาที
    if getattr(sys, "frozen", False):
        cmd = 'for /l %i in (1,1,60) do @if exist "%ATF_SELF%" (del /f /q "%ATF_SELF%" >nul 2>&1 & ping 127.0.0.1 -n 2 >nul)'
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
        subprocess.Popen(
            "cmd.exe /d /c " + cmd,
            env=dict(env, ATF_SELF=exe_path),
            cwd=os.environ.get("TEMP") or None,
            creationflags=0x08000000,  # CREATE_NO_WINDOW
            close_fds=True,
        )


if __name__ == "__main__":
    main()
'''


def detect_renpy_game_name(game_dir: str, manifest: Dict[str, Any]) -> str:
    """ดึงชื่อเกมจาก options.rpy (config.name / build.name) หรือชื่อโฟลเดอร์เกม"""
    opt_path = os.path.join(game_dir, "options.rpy")
    if os.path.exists(opt_path):
        try:
            with open(opt_path, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            for pat in (
                r'define\s+config\.name\s*=\s*(?:_\()?\s*["\']([^"\']+)["\']',
                r'define\s+build\.name\s*=\s*["\']([^"\']+)["\']',
            ):
                m = re.search(pat, txt)
                if m:
                    raw = m.group(1).strip()
                    safe = re.sub(r'[<>:"/\\|?*]+', "", raw).strip()
                    if safe:
                        return safe
        except Exception:
            pass
    parent = os.path.basename(os.path.dirname(os.path.abspath(game_dir)))
    return re.sub(r'[<>:"/\\|?*]+', "", parent).strip() or "RenPyGame"


def _build_donate_splash_block(tl_font_rel: str) -> str:
    template = r'''
__DONATE_START__
init -999 python:
    def _atf_run_donate_popup():
        import os
        import subprocess
        import sys

        if not sys.platform.startswith("win"):
            return

        img_path = os.path.join(config.gamedir, "images", "atf_donate_cover.jpg")
        if not os.path.exists(img_path):
            return

        ps_script = r"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$imgPath = $env:ATF_DONATE_IMG
$origImg = [System.Drawing.Image]::FromFile($imgPath)

$screen = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$maxW = [int]($screen.Width * 0.72)
$maxH = [int]($screen.Height * 0.72)
$ratio = [Math]::Min($maxW / $origImg.Width, $maxH / $origImg.Height)
if ($ratio -gt 1.0) { $ratio = 1.0 }
$winW = [int]($origImg.Width * $ratio)
$winH = [int]($origImg.Height * $ratio)

$form = New-Object System.Windows.Forms.Form
$form.FormBorderStyle = [System.Windows.Forms.FormBorderStyle]::None
$form.StartPosition = [System.Windows.Forms.FormStartPosition]::CenterScreen
$form.Size = New-Object System.Drawing.Size($winW, $winH)
$form.TopMost = $true
$form.KeyPreview = $true
$form.BackColor = [System.Drawing.Color]::Black

$pic = New-Object System.Windows.Forms.PictureBox
$pic.Dock = [System.Windows.Forms.DockStyle]::Fill
$pic.SizeMode = [System.Windows.Forms.PictureBoxSizeMode]::StretchImage
$pic.Image = $origImg
$form.Controls.Add($pic)

$barH = 8
$barBg = New-Object System.Windows.Forms.Panel
$barBg.BackColor = [System.Drawing.Color]::FromArgb(30, 35, 45)
$barBg.Location = New-Object System.Drawing.Point(0, ($winH - $barH))
$barBg.Size = New-Object System.Drawing.Size($winW, $barH)
$pic.Controls.Add($barBg)

$barFill = New-Object System.Windows.Forms.Panel
$barFill.BackColor = [System.Drawing.Color]::FromArgb(0, 235, 255)
$barFill.Location = New-Object System.Drawing.Point(0, 0)
$barFill.Size = New-Object System.Drawing.Size(0, $barH)
$barBg.Controls.Add($barFill)

$closeBtn = New-Object System.Windows.Forms.Label
$closeBtn.Text = "X"
$closeBtn.Font = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$closeBtn.ForeColor = [System.Drawing.Color]::White
$closeBtn.BackColor = [System.Drawing.Color]::FromArgb(180, 0, 0, 0)
$closeBtn.TextAlign = [System.Drawing.ContentAlignment]::MiddleCenter
$closeBtn.Size = New-Object System.Drawing.Size(36, 36)
$closeBtn.Location = New-Object System.Drawing.Point(($winW - 46), 10)
$closeBtn.Cursor = [System.Windows.Forms.Cursors]::Hand
$closeBtn.Visible = $false
$pic.Controls.Add($closeBtn)

$script:ready = $false
$script:allowExit = $false
$script:elapsedMs = 0
$totalMs = 5000

$finishAction = {
    if ($script:ready) {
        $script:allowExit = $true
        $form.Close()
    }
}

$closeBtn.Add_Click($finishAction)
$pic.Add_Click($finishAction)
$form.Add_KeyDown({ param($s, $e)
    if ($script:ready) {
        $script:allowExit = $true
        $form.Close()
    }
})

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 50
$timer.Add_Tick({
    $script:elapsedMs += 50
    $frac = [Math]::Min(1.0, $script:elapsedMs / $totalMs)
    $barFill.Width = [int]($winW * $frac)
    if ($script:elapsedMs -ge $totalMs) {
        $timer.Stop()
        $script:ready = $true
        $closeBtn.Visible = $true
        $pic.Cursor = [System.Windows.Forms.Cursors]::Hand
    }
})
$timer.Start()

[void]$form.ShowDialog()
$origImg.Dispose()
if ($script:allowExit) { exit 0 } else { exit 1 }
"""
        env = dict(os.environ)
        env["ATF_DONATE_IMG"] = img_path
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-STA", "-Command", ps_script],
            env=env,
            creationflags=0x08000000,
        )
        if proc.returncode != 0:
            renpy.quit()
            sys.exit(0)

    _atf_run_donate_popup()
__DONATE_END__
'''
    return template.replace("__DONATE_START__", DONATE_MARKER_START).replace("__DONATE_END__", DONATE_MARKER_END)


def _embed_donate_splash_in_options(
    orig_options_path: str,
    dst_options_path: str,
    tl_font_rel: str,
) -> None:
    """ฝังโค้ด Donate Splash ลงในสำเนา options.rpy (ไม่สร้างไฟล์ .rpy แยก)"""
    with open(orig_options_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # ลบบล็อกเก่าออกก่อนหากเคยฝังไว้ (Idempotent)
    content = re.sub(
        rf"\n?{re.escape(DONATE_MARKER_START)}.*?{re.escape(DONATE_MARKER_END)}\n?",
        "\n",
        content,
        flags=re.DOTALL,
    )
    splash_block = _build_donate_splash_block(tl_font_rel)
    os.makedirs(os.path.dirname(dst_options_path), exist_ok=True)
    with open(dst_options_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.rstrip() + "\n" + splash_block)


def snapshot_original_game(orig_dir: str, out_dir: str) -> str:
    """
    บันทึกโครงสร้างไฟล์เกมต้นฉบับก่อนถอดสคริปต์ด้วย unren (Pre-Unren Snapshot)
    ลงใน `<out_dir>/backups/original_manifest.json` และสำรอง `.rpyc`/`.rpy` ต้นฉบับไว้ใน `<out_dir>/backups/orig_files/`
    เพื่อให้ `Thai_mod_Uninstall.exe` คืนค่าเกมกลับสู่สภาพตั้งต้นได้ 100% โดยไม่ทิ้งซาก `.rpy`
    """
    if not orig_dir or not os.path.isdir(orig_dir):
        raise FileNotFoundError(f"ไม่พบโฟลเดอร์เกมต้นฉบับ: {orig_dir}")

    cand_game = os.path.join(orig_dir, "game")
    orig_game_dir = cand_game if os.path.isdir(cand_game) else orig_dir

    backups_root = os.path.join(out_dir, "backups")
    orig_files_dir = os.path.join(backups_root, "orig_files")
    if os.path.exists(orig_files_dir):
        shutil.rmtree(orig_files_dir, ignore_errors=True)
    os.makedirs(orig_files_dir, exist_ok=True)

    skip_dirs = {"tl", "cache", "__pycache__", "saves", "python-packages"}
    all_files: List[str] = []
    rpy_files: List[str] = []
    rpyc_files: List[str] = []

    for root, dirs, files in os.walk(orig_game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for fn in sorted(files):
            full_p = os.path.join(root, fn)
            rel_p = os.path.relpath(full_p, orig_game_dir).replace("\\", "/")
            all_files.append(rel_p)
            low = fn.lower()
            if low.endswith(".rpy"):
                rpy_files.append(rel_p)
                dst_p = os.path.join(orig_files_dir, rel_p.replace("/", os.sep))
                os.makedirs(os.path.dirname(dst_p), exist_ok=True)
                shutil.copy2(full_p, dst_p)
            elif low.endswith(".rpyc"):
                rpyc_files.append(rel_p)
                dst_p = os.path.join(orig_files_dir, rel_p.replace("/", os.sep))
                os.makedirs(os.path.dirname(dst_p), exist_ok=True)
                shutil.copy2(full_p, dst_p)

    manifest_data = {
        "source_game_dir": os.path.abspath(orig_game_dir),
        "files": all_files,
        "rpy_files": rpy_files,
        "rpyc_files": rpyc_files,
    }
    manifest_path = os.path.join(backups_root, "original_manifest.json")
    tmp_p = manifest_path + ".tmp"
    with open(tmp_p, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_p, manifest_path)
    print(
        f"📸 [Original Snapshot] บันทึกสภาพเกมต้นฉบับสำเร็จ -> {manifest_path} "
        f"(ทั้งหมด {len(all_files):,} ไฟล์ | .rpyc={len(rpyc_files):,} | .rpy={len(rpy_files):,})"
    )
    return manifest_path


def build_renpy_mod_package(
    manifest: Dict[str, Any],
    dry_run: bool = False,
    with_credits: bool = False,
    orig_dir: Optional[str] = None,
) -> Optional[str]:
    """
    สร้างโฟลเดอร์ mod_package/, uninstaller.exe, และแพ็กเป็น
    `<output_dir>/<GameName>_thai_mod (by Kotoba Works).zip`
    - ค่าเริ่มต้น `with_credits=False` จะยังไม่ฝังเครดิต/ภาพ Donate จนกว่าจะสั่ง `--with-credits`
    """
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_dir = manifest.get("output_dir")

    if not game_dir or not tl_dir or not out_dir or dry_run:
        return None

    orig_manifest_path = os.path.join(out_dir, "backups", "original_manifest.json")
    snap_src = orig_dir or manifest.get("original_game_dir")
    if snap_src and (orig_dir or not os.path.exists(orig_manifest_path)):
        snapshot_original_game(snap_src, out_dir)

    orig_manifest: Dict[str, Any] = {}
    if os.path.exists(orig_manifest_path):
        try:
            with open(orig_manifest_path, "r", encoding="utf-8") as omf:
                orig_manifest = json.load(omf) or {}
        except Exception:
            orig_manifest = {}
    orig_rpy_set = set(orig_manifest.get("rpy_files", []))
    orig_rpyc_set = set(orig_manifest.get("rpyc_files", []))
    orig_files_bak_dir = os.path.join(out_dir, "backups", "orig_files")

    game_name = detect_renpy_game_name(game_dir, manifest)
    lang_name = os.path.basename(os.path.normpath(tl_dir))

    mod_pkg_dir = os.path.join(out_dir, "mod_package")
    if os.path.exists(mod_pkg_dir):
        shutil.rmtree(mod_pkg_dir, ignore_errors=True)
    os.makedirs(mod_pkg_dir, exist_ok=True)

    mod_game_dir = os.path.join(mod_pkg_dir, "game")
    os.makedirs(mod_game_dir, exist_ok=True)

    added_dirs: List[str] = [f"game/tl/{lang_name}"]
    added_files: List[str] = []
    modified_files: List[Dict[str, str]] = []

    # 1. คัดลอก game/tl/<lang>/ ทั้งหมด (คำแปล .rpy, ฟอนต์ไทย, ภาพปุ่ม UI ภาษาไทย)
    dst_tl_dir = os.path.join(mod_game_dir, "tl", lang_name)
    shutil.copytree(tl_dir, dst_tl_dir, ignore=shutil.ignore_patterns("*.rpyc", "*.tmp"))

    # 2. คัดลอกภาพปก Donate (CoffeeMe_Donation.jpg) เฉพาะเมื่อสั่ง --with-credits เท่านั้น
    if with_credits:
        donate_src = os.path.join(WORKSPACE_ROOT, "CoffeeMe_Donation.jpg")
        if os.path.exists(donate_src):
            donate_dst = os.path.join(mod_game_dir, "images", "atf_donate_cover.jpg")
            os.makedirs(os.path.dirname(donate_dst), exist_ok=True)
            shutil.copy2(donate_src, donate_dst)
            added_files.append("game/images/atf_donate_cover.jpg")
        else:
            print(f"⚠️ [Mod Packager] ไม่พบไฟล์ภาพ Donate ที่: {donate_src}")
    else:
        print("ℹ️ [Mod Packager] โหมดทดสอบ (ไม่ฝังเครดิต/ภาพ Donate — ใส่ `--with-credits` เมื่อพร้อมเผยแพร่)")

    # 3. ฝังโค้ด Donate Splash ลงใน options.rpy (ภายใน mod_package) และเก็บต้นฉบับไว้คืนค่า
    tl_font_rel = f"tl/{lang_name}/fonts/LeelawUI.ttf"
    fonts_sub = os.path.join(dst_tl_dir, "fonts")
    if os.path.isdir(fonts_sub):
        for fn in sorted(os.listdir(fonts_sub)):
            if fn.lower().endswith((".ttf", ".otf")):
                tl_font_rel = f"tl/{lang_name}/fonts/{fn}"
                break

    restore_staging = os.path.join(out_dir, "_uninstaller_build")
    if os.path.exists(restore_staging):
        shutil.rmtree(restore_staging, ignore_errors=True)
    restore_bundle_dir = os.path.join(restore_staging, "restore_bundle")
    originals_dir = os.path.join(restore_bundle_dir, "originals")
    os.makedirs(originals_dir, exist_ok=True)

    scripts_bak_dir = os.path.join(out_dir, "backups", "scripts")
    os.makedirs(scripts_bak_dir, exist_ok=True)

    # สำรอง options.rpy ต้นฉบับไว้ (หากยังไม่เคยสำรอง) และฝัง Donate Splash เฉพาะเมื่อ with_credits=True
    orig_options = os.path.join(game_dir, "options.rpy")
    if os.path.exists(orig_options):
        bak_opt = os.path.join(scripts_bak_dir, "options.rpy")
        if not os.path.exists(bak_opt):
            with open(orig_options, "r", encoding="utf-8", errors="ignore") as f_opt:
                if DONATE_MARKER_START not in f_opt.read():
                    shutil.copy2(orig_options, bak_opt)
        if with_credits:
            _embed_donate_splash_in_options(
                orig_options_path=orig_options,
                dst_options_path=os.path.join(mod_game_dir, "options.rpy"),
                tl_font_rel=tl_font_rel,
            )

    def _register_mod_script(rel_in_game: str, mod_target_p: str, bak_fn: str, src_bak_p: str) -> None:
        # ตรวจสอบว่าต้นฉบับก่อน unren มีไฟล์ .rpy นี้จริงหรือไม่ หรือมี .rpyc ต้นฉบับให้คืนค่าหรือไม่
        rpyc_rel = rel_in_game + "c"
        orig_rpyc_src = os.path.join(orig_files_bak_dir, rpyc_rel.replace("/", os.sep))
        is_native_rpy = bool(orig_manifest and rel_in_game in orig_rpy_set)

        if not is_native_rpy and os.path.exists(orig_rpyc_src):
            # ต้นฉบับไม่มี .rpy (มีแต่ .rpyc): ให้ลบ .rpy ของ Mod ทิ้งทั้งหมด และคืนค่า .rpyc ต้นฉบับแทน!
            added_files.append(f"game/{rel_in_game}")
            rpyc_bak_fn = bak_fn + "c"
            shutil.copy2(orig_rpyc_src, os.path.join(originals_dir, rpyc_bak_fn))
            modified_files.append({
                "rel_path": f"game/{rpyc_rel}",
                "backup_name": rpyc_bak_fn,
            })
        elif orig_manifest and not is_native_rpy and rpyc_rel not in orig_rpyc_set:
            # ต้นฉบับอยู่ใน .rpa (ไม่มีทั้ง .rpy และ .rpyc หลวมๆ): ให้ลบ .rpy ของ Mod และ .rpyc ทิ้งทั้งหมด
            added_files.append(f"game/{rel_in_game}")
        else:
            # ต้นฉบับมี .rpy จริง หรือยังไม่มี snapshot .rpyc ต้นฉบับ: คืนค่าไฟล์ .rpy เดิมที่สะอาด
            shutil.copy2(src_bak_p, os.path.join(originals_dir, bak_fn))
            modified_files.append({
                "rel_path": f"game/{rel_in_game}",
                "backup_name": bak_fn,
            })

    # 4. รวบรวมสคริปต์ .rpy ต้นฉบับทั้งหมดที่ถูกแก้ไข (อ้างอิงพาธ 1:1 จาก _backup_index.json ป้องกันปัญหาไฟล์ที่มี '__')
    seen_rel = set()
    missing_rpyc_warn = False
    if os.path.isdir(scripts_bak_dir):
        idx_map: Dict[str, str] = {}
        idx_file = os.path.join(scripts_bak_dir, "_backup_index.json")
        if os.path.exists(idx_file):
            try:
                with open(idx_file, "r", encoding="utf-8") as ix_f:
                    idx_map = json.load(ix_f)
            except Exception:
                idx_map = {}
        for bak_fn in sorted(os.listdir(scripts_bak_dir)):
            if bak_fn == "_backup_index.json" or bak_fn.endswith(".tmp"):
                continue
            rel_in_game = idx_map.get(bak_fn) or bak_fn.replace("__", "/")
            if rel_in_game == "options.rpy" and not with_credits:
                # หากไม่ฝังเครดิต และ options.rpy ใน game/ เหมือนต้นฉบับ 100% ไม่ต้องแพ็ก options.rpy ลง mod
                cur_opt = os.path.join(game_dir, "options.rpy")
                src_opt = os.path.join(scripts_bak_dir, bak_fn)
                if os.path.exists(cur_opt) and open(cur_opt, "rb").read() == open(src_opt, "rb").read():
                    continue
            cur_game_file = os.path.join(game_dir, rel_in_game.replace("/", os.sep))
            mod_target = os.path.join(mod_game_dir, rel_in_game.replace("/", os.sep))
            src_bak = os.path.join(scripts_bak_dir, bak_fn)

            if not os.path.exists(mod_target) and os.path.exists(cur_game_file):
                os.makedirs(os.path.dirname(mod_target), exist_ok=True)
                shutil.copy2(cur_game_file, mod_target)
                if rel_in_game == "options.rpy" and not with_credits:
                    with open(mod_target, "r", encoding="utf-8", errors="ignore") as mf_opt:
                        opt_txt = mf_opt.read()
                    if DONATE_MARKER_START in opt_txt:
                        opt_clean = re.sub(
                            rf"\n?{re.escape(DONATE_MARKER_START)}.*?{re.escape(DONATE_MARKER_END)}\n?",
                            "\n",
                            opt_txt,
                            flags=re.DOTALL,
                        )
                        with open(mod_target, "w", encoding="utf-8", newline="\n") as mf_opt:
                            mf_opt.write(opt_clean)

            if os.path.exists(mod_target):
                if not orig_manifest:
                    missing_rpyc_warn = True
                _register_mod_script(rel_in_game, mod_target, bak_fn, src_bak)
                seen_rel.add(rel_in_game)

    # รวม game/atf_i18n_helper.rpy (ถ้ามี) เข้า Mod Package และ Uninstaller added_files
    i18n_helper_src = os.path.join(game_dir, "atf_i18n_helper.rpy")
    if os.path.exists(i18n_helper_src):
        shutil.copy2(i18n_helper_src, os.path.join(mod_game_dir, "atf_i18n_helper.rpy"))
        added_files.append("game/atf_i18n_helper.rpy")
        added_files.append("game/atf_i18n_helper.rpyc")

    if missing_rpyc_warn:
        print("⚠️ [Mod Packager] ยังไม่มี Snapshot ต้นฉบับก่อน unren -> แนะนำให้รัน `python atf.py snapshot --orig-dir <โฟลเดอร์เกมต้นฉบับ>` 1 ครั้ง เพื่อให้ Uninstaller ลบ .rpy ที่เกิดจาก unren และคืน .rpyc ต้นฉบับได้เกลี้ยง 100%")

    # 4b. สแกนแบบ Universal หาไฟล์ .rpy ใน game/ ที่มีปุ่มสลับภาษา Language("<lang>") (เผื่อถูกแทรกก่อนมีระบบ backup)
    lang_action_re = re.compile(rf'\bLanguage\s*\(\s*(["\']){re.escape(lang_name)}\1\s*\)')
    atf_switcher_block_re = re.compile(
        r'\n?[ \t]*## \[ATF\] Language Switcher\n[ \t]*vbox:\n(?:[ \t]+.*\n)+',
    )
    single_lang_btn_re = re.compile(
        rf'^[ \t]*textbutton\s+_\(\s*(["\']){re.escape(lang_name)}\1\s*\)\s+action\s+Language\s*\(\s*(["\']){re.escape(lang_name)}\2\s*\)\s*\r?\n',
        re.MULTILINE,
    )
    for root_g, dirs_g, files_g in os.walk(game_dir):
        dirs_g[:] = [d for d in dirs_g if d.lower() not in ("tl", "cache", "__pycache__", "saves")]
        for fn_g in sorted(files_g):
            if not fn_g.lower().endswith(".rpy"):
                continue
            cur_game_file = os.path.join(root_g, fn_g)
            rel_in_game = os.path.relpath(cur_game_file, game_dir).replace("\\", "/")
            if rel_in_game in seen_rel:
                continue
            try:
                with open(cur_game_file, "r", encoding="utf-8", errors="ignore") as cf:
                    txt = cf.read()
            except Exception:
                continue
            if lang_action_re.search(txt):
                mod_target = os.path.join(mod_game_dir, rel_in_game.replace("/", os.sep))
                os.makedirs(os.path.dirname(mod_target), exist_ok=True)
                shutil.copy2(cur_game_file, mod_target)
                seen_rel.add(rel_in_game)
                bak_fn = rel_in_game.replace("/", "__")
                orig_txt = atf_switcher_block_re.sub("\n", txt)
                orig_txt = single_lang_btn_re.sub("", orig_txt)
                tmp_bak_p = os.path.join(restore_staging, f"_clean_{bak_fn}")
                with open(tmp_bak_p, "w", encoding="utf-8", newline="\n") as bf:
                    bf.write(orig_txt)
                _register_mod_script(rel_in_game, mod_target, bak_fn, tmp_bak_p)

    # 4c. ตรวจสอบไฟล์ทั้งหมดใน mod_package/game/: ไฟล์ใดไม่ได้อยู่ใน modified_files และไม่อยู่ใน added_dirs ให้เพิ่มเข้า added_files อัตโนมัติ
    mod_rel_set = {m["rel_path"] for m in modified_files}
    tl_rel_prefix = f"game/tl/{lang_name}/"
    added_set = set(added_files)
    for root_m, _, files_m in os.walk(mod_game_dir):
        for fn_m in sorted(files_m):
            full_m = os.path.join(root_m, fn_m)
            rel_m = "game/" + os.path.relpath(full_m, mod_game_dir).replace("\\", "/")
            if rel_m.startswith(tl_rel_prefix) or rel_m in mod_rel_set or rel_m in added_set:
                continue
            added_files.append(rel_m)
            added_set.add(rel_m)

    # 5. เขียน restore_manifest.json และคอมไพล์ uninstaller.exe ด้วย PyInstaller
    restore_manifest = {
        "game_name": game_name,
        "added_dirs": added_dirs,
        "added_files": added_files,
        "modified_files": modified_files,
    }
    with open(os.path.join(restore_bundle_dir, "restore_manifest.json"), "w", encoding="utf-8") as mf:
        json.dump(restore_manifest, mf, ensure_ascii=False, indent=2)

    uninstaller_py = os.path.join(restore_staging, "uninstaller.py")
    with open(uninstaller_py, "w", encoding="utf-8") as uf:
        uf.write(UNINSTALLER_SOURCE_TEMPLATE)

    print("🔨 [Mod Packager] กำลังสร้าง Thai_mod_Uninstall.exe...")
    try:
        print(f"✅ [Mod Packager] สร้าง Thai_mod_Uninstall.exe สำเร็จ -> {build_uninstaller(uninstaller_py, restore_bundle_dir, mod_pkg_dir, restore_staging)}")
    except RuntimeError as e:
        print(f"⚠️ [Mod Packager] {e}")

    shutil.rmtree(restore_staging, ignore_errors=True)

    # 6. บีบอัดเป็นไฟล์ .zip: <ชื่อเกม>_thai_mod (by Kotoba Works).zip
    zip_name = f"{game_name}_thai_mod (by Kotoba Works).zip"
    zip_path = os.path.join(out_dir, zip_name)
    zip_folder(mod_pkg_dir, zip_path)

    print(f"📦 [Mod Packager] สร้างไฟล์แพ็กเกจ Mod สำเร็จ -> {zip_path}")
    return zip_path
