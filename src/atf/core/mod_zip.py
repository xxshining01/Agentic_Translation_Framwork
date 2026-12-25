"""ส่วนที่ตัวแพ็ก Mod ของทุกเอนจินใช้ร่วมกัน: สร้าง uninstaller .exe และบีบอัด .zip"""
import os
import subprocess
import sys
import zipfile

UNINSTALLER_NAME = "Thai_mod_Uninstall"


def build_uninstaller(script: str, bundle_dir: str, dist_dir: str, staging: str) -> str:
    """คอมไพล์ script เป็น <dist_dir>/Thai_mod_Uninstall.exe โดยฝัง bundle_dir ไว้ข้างใน (restore_bundle)"""
    exe = os.path.join(dist_dir, UNINSTALLER_NAME + ".exe")
    res = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--onefile", "--noconsole", "--name", UNINSTALLER_NAME,
         "--distpath", dist_dir, "--workpath", os.path.join(staging, "build"), "--specpath", staging,
         "--add-data", f"{bundle_dir}{os.pathsep}restore_bundle", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0 or not os.path.exists(exe):
        raise RuntimeError(f"สร้าง {UNINSTALLER_NAME}.exe ไม่สำเร็จ (ต้องมี PyInstaller: pip install pyinstaller): {res.stderr[-500:]}")
    return exe


def zip_folder(folder: str, zip_path: str) -> str:
    tmp = zip_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(folder):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                zf.write(full, os.path.relpath(full, folder))
    os.replace(tmp, zip_path)  # zip เดิมอยู่ครบจนกว่าไฟล์ใหม่จะเสร็จ
    return zip_path
