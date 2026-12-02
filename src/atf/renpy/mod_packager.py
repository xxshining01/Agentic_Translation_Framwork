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
import subprocess
import sys
import zipfile
from typing import Any, Dict, List, Optional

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

    # 1. ลบโฟลเดอร์และไฟล์ที่ Mod เพิ่มเข้ามา (ไม่แตะไฟล์ .zip)
    for rel_dir in manifest.get("added_dirs", []):
        target_d = os.path.join(game_root, rel_dir.replace("/", os.sep))
        if os.path.isdir(target_d):
            shutil.rmtree(target_d, ignore_errors=True)

    for rel_file in manifest.get("added_files", []):
        if rel_file.lower().endswith(".zip"):
            continue
        target_f = os.path.join(game_root, rel_file.replace("/", os.sep))
        if os.path.exists(target_f):
            try:
                os.remove(target_f)
            except Exception:
                pass
        # ลบ .rpyc ของไฟล์ Mod ถ้ามี
        if target_f.lower().endswith(".rpy"):
            rpyc_p = target_f + "c"
            if os.path.exists(rpyc_p):
                try:
                    os.remove(rpyc_p)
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
            os.makedirs(os.path.dirname(dst_file), exist_ok=True)
            shutil.copy2(src_bak, dst_file)
            if dst_file.lower().endswith(".rpy"):
                rpyc_p = dst_file + "c"
                if os.path.exists(rpyc_p):
                    try:
                        os.remove(rpyc_p)
                    except Exception:
                        pass

    msgbox(
        f"Uninstall Complete - {game_name}",
        "ถอนการติดตั้ง Thai Mod และคืนค่าไฟล์ต้นฉบับเรียบร้อยแล้ว!\nโปรแกรมถอนการติดตั้งจะลบตัวเองออกจากโฟลเดอร์เกมทันที",
        0x40,
    )

    # 3. สั่งลบตัวเอง (Thai_mod_Uninstall.exe) ด้วย .bat ชั่วคราวใน %TEMP% (แก้ปัญหา list2cmdline quote escaping)
    if getattr(sys, "frozen", False):
        import tempfile
        bat_path = os.path.join(tempfile.gettempdir(), f"atf_self_del_{os.getpid()}.bat")
        bat_content = (
            "@echo off\r\n"
            ":loop\r\n"
            f'del /f /q "{exe_path}" >nul 2>&1\r\n'
            f'if exist "{exe_path}" (\r\n'
            "    ping 127.0.0.1 -n 2 >nul\r\n"
            "    goto loop\r\n"
            ")\r\n"
            'del /f /q "%~f0" >nul 2>&1\r\n'
        )
        with open(bat_path, "w", encoding="utf-8") as bf:
            bf.write(bat_content)
        subprocess.Popen(
            f'cmd.exe /c "{bat_path}"',
            shell=True,
            creationflags=0x08000000 | 0x00000008,  # CREATE_NO_WINDOW | DETACHED_PROCESS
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


def build_renpy_mod_package(
    manifest: Dict[str, Any],
    dry_run: bool = False,
) -> Optional[str]:
    """
    สร้างโฟลเดอร์ mod_package/, uninstaller.exe, และแพ็กเป็น
    `<output_dir>/<GameName>_thai_mod (by Kotoba Works).zip`
    """
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_dir = manifest.get("output_dir")

    if not game_dir or not tl_dir or not out_dir or dry_run:
        return None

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

    # 2. คัดลอกภาพปก Donate (CoffeeMe_Donation.jpg) จาก root directory เข้า game/images/atf_donate_cover.jpg
    donate_src = os.path.join(WORKSPACE_ROOT, "CoffeeMe_Donation.jpg")
    if os.path.exists(donate_src):
        donate_dst = os.path.join(mod_game_dir, "images", "atf_donate_cover.jpg")
        os.makedirs(os.path.dirname(donate_dst), exist_ok=True)
        shutil.copy2(donate_src, donate_dst)
        added_files.append("game/images/atf_donate_cover.jpg")
    else:
        print(f"⚠️ [Mod Packager] ไม่พบไฟล์ภาพ Donate ที่: {donate_src}")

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

    # สำรอง options.rpy ต้นฉบับไว้ (หากยังไม่เคยสำรอง) แล้วฝัง Donate Splash ลง mod_package/game/options.rpy
    orig_options = os.path.join(game_dir, "options.rpy")
    if os.path.exists(orig_options):
        bak_opt = os.path.join(scripts_bak_dir, "options.rpy")
        if not os.path.exists(bak_opt):
            # ตรวจว่าใน game_dir/options.rpy มี marker อยู่แล้วหรือไม่ ถ้าไม่มีจึงสำรอง
            with open(orig_options, "r", encoding="utf-8", errors="ignore") as f_opt:
                if DONATE_MARKER_START not in f_opt.read():
                    shutil.copy2(orig_options, bak_opt)
        _embed_donate_splash_in_options(
            orig_options_path=orig_options,
            dst_options_path=os.path.join(mod_game_dir, "options.rpy"),
            tl_font_rel=tl_font_rel,
        )

    # 4. รวบรวมสคริปต์ .rpy ต้นฉบับทั้งหมดที่ถูกแก้ไข (ตั้งแต่ก่อน audit / language button จนถึงปัจจุบัน)
    seen_rel = set()
    if os.path.isdir(scripts_bak_dir):
        for bak_fn in sorted(os.listdir(scripts_bak_dir)):
            rel_in_game = bak_fn.replace("__", "/")
            cur_game_file = os.path.join(game_dir, rel_in_game.replace("/", os.sep))
            mod_target = os.path.join(mod_game_dir, rel_in_game.replace("/", os.sep))
            src_bak = os.path.join(scripts_bak_dir, bak_fn)

            if not os.path.exists(mod_target) and os.path.exists(cur_game_file):
                os.makedirs(os.path.dirname(mod_target), exist_ok=True)
                shutil.copy2(cur_game_file, mod_target)

            if os.path.exists(mod_target):
                shutil.copy2(src_bak, os.path.join(originals_dir, bak_fn))
                modified_files.append({
                    "rel_path": f"game/{rel_in_game}",
                    "backup_name": bak_fn,
                })
                seen_rel.add(rel_in_game)

    # 4b. ตรวจสอบไฟล์สคริปต์ที่อาจถูกแก้ก่อนระบบ backup จะเริ่มทำงาน (เช่น screens.rpy ที่มีปุ่ม Language, phone.rpy, replay.rpy, gallery.rpy)
    extra_mod_candidates = [
        ("screens.rpy", lambda t: f'Language("{lang_name}")' in t),
        ("phone.rpy", lambda t: "message_text = __(message_text)" in t or 'layout "greedy"' in t),
        ("script/replay.rpy", lambda t: "__(Replay_items" in t or '_("{color=#' in t),
        ("script/gallery.rpy", lambda t: '_("{color=#' in t),
    ]
    for rel_in_game, pred in extra_mod_candidates:
        if rel_in_game in seen_rel:
            continue
        cur_game_file = os.path.join(game_dir, rel_in_game.replace("/", os.sep))
        if not os.path.exists(cur_game_file):
            continue
        try:
            with open(cur_game_file, "r", encoding="utf-8", errors="ignore") as cf:
                txt = cf.read()
        except Exception:
            continue
        if pred(txt):
            mod_target = os.path.join(mod_game_dir, rel_in_game.replace("/", os.sep))
            os.makedirs(os.path.dirname(mod_target), exist_ok=True)
            shutil.copy2(cur_game_file, mod_target)
            seen_rel.add(rel_in_game)
            # หากเป็น screens.rpy และยังไม่มี backup ให้สร้างต้นฉบับก่อนใส่ปุ่มภาษาไว้คืนค่า
            bak_fn = rel_in_game.replace("/", "__")
            if rel_in_game == "screens.rpy":
                orig_txt = re.sub(
                    rf'^\s*textbutton\s+_\("{re.escape(lang_name)}"\)\s+action\s+Language\("{re.escape(lang_name)}"\)\s*\r?\n',
                    "",
                    txt,
                    flags=re.MULTILINE,
                )
                with open(os.path.join(originals_dir, bak_fn), "w", encoding="utf-8", newline="\n") as bf:
                    bf.write(orig_txt)
                modified_files.append({
                    "rel_path": f"game/{rel_in_game}",
                    "backup_name": bak_fn,
                })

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

    uninstaller_exe_dst = os.path.join(mod_pkg_dir, "Thai_mod_Uninstall.exe")
    print("🔨 [Mod Packager] กำลังสร้าง Thai_mod_Uninstall.exe...")
    pyinstaller_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",
        "--name", "Thai_mod_Uninstall",
        "--distpath", mod_pkg_dir,
        "--workpath", os.path.join(restore_staging, "build"),
        "--specpath", restore_staging,
        "--add-data", f"{restore_bundle_dir}{os.pathsep}restore_bundle",
        uninstaller_py,
    ]
    res = subprocess.run(pyinstaller_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0 or not os.path.exists(uninstaller_exe_dst):
        print(f"⚠️ [Mod Packager] สร้าง Thai_mod_Uninstall.exe ไม่สำเร็จ: {res.stderr[-500:]}")
    else:
        print(f"✅ [Mod Packager] สร้าง Thai_mod_Uninstall.exe สำเร็จ -> {uninstaller_exe_dst}")

    shutil.rmtree(restore_staging, ignore_errors=True)

    # 6. บีบอัดเป็นไฟล์ .zip: <ชื่อเกม>_thai_mod (by Kotoba Works).zip
    zip_name = f"{game_name}_thai_mod (by Kotoba Works).zip"
    zip_path = os.path.join(out_dir, zip_name)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(mod_pkg_dir):
            for fn in sorted(files):
                full_p = os.path.join(root, fn)
                arcname = os.path.relpath(full_p, mod_pkg_dir)
                zf.write(full_p, arcname)

    print(f"📦 [Mod Packager] สร้างไฟล์แพ็กเกจ Mod สำเร็จ -> {zip_path}")
    return zip_path
