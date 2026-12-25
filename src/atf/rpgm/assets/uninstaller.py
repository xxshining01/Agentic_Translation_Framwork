#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ตัวถอนแพตช์ของเกม RPG Maker (คอมไพล์เป็น Thai_mod_Uninstall.exe โดย mod_packager.py) ใช้เฉพาะ standard library"""
import ctypes
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys

YES, NO, CANCEL = 6, 7, 2


def _path(root, rel):
    return os.path.join(root, *rel.split("/"))


def _sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _unlock(p):
    if os.path.exists(p):
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)


def _remove(p):
    _unlock(p)
    os.remove(p)


def _rmtree(p):
    def retry(func, path, _):
        _unlock(path)
        func(path)
    shutil.rmtree(p, onerror=retry)


def is_installed(root, man):
    """ตัวถอนอยู่ในโฟลเดอร์เกมที่ลงแพตช์นี้จริง (กันลบไฟล์ผิดที่)"""
    return os.path.isfile(_path(root, man["marker"]))


def leftovers(root, man, skip=()):
    """ไฟล์ที่ไม่มีในเกมต้นฉบับ (เกมสร้างเองตอนเล่น หรือผู้เล่นใส่เพิ่ม) หลังถอนแพตช์แล้ว; ไม่รู้รายการต้นฉบับ = ว่าง"""
    if not man.get("known_files"):
        return []
    known = {k.lower() for k in man["known_files"]} | {k.lower() for k in man["added"]}
    known |= {os.path.relpath(s, root).replace("\\", "/").lower() for s in skip}
    out = []
    for cur, _, files in os.walk(root):
        for fn in files:
            rel = os.path.relpath(os.path.join(cur, fn), root).replace("\\", "/")
            in_save = any(rel.lower().startswith(d.lower() + "/") for d in man["save_dirs"])
            if rel.lower() not in known and not rel.lower().endswith(".zip") and not in_save:
                out.append(rel)
    return sorted(out)


def uninstall(root, bundle, man, full, extras=(), appdata=""):
    """full = ลบเซฟ ค่าตั้งเกม และโปรไฟล์ของ NW.js ด้วย (เหมือนไม่เคยเปิดเล่น) -> รายการข้อผิดพลาด (ว่าง = สำเร็จ)"""
    errors, touched = [], set()

    def attempt(label, fn, *args):
        try:
            fn(*args)
        except OSError as e:
            errors.append(f"{label}: {e.strerror or e}")

    def restore(item):
        src, dst = os.path.join(bundle, "originals", item["backup"]), _path(root, item["rel"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".atf_restore"
        shutil.copyfile(src, tmp)
        if _sha(tmp) != item["sha256"]:
            os.remove(tmp)
            raise OSError("ไฟล์สำรองเสียหาย")
        _unlock(dst)
        os.replace(tmp, dst)
        os.utime(dst, ns=(item["mtime_ns"], item["mtime_ns"]))

    for item in man["modified"]:  # คืนต้นฉบับก่อนลบ: ถ้าหยุดกลางทาง เกมยังเปิดได้
        attempt(item["rel"], restore, item)
    for rel in [r for r in man["added"] if r != man["marker"]] + list(extras):
        p = _path(root, rel)
        if os.path.isfile(p):
            attempt(rel, _remove, p)
            touched.add(os.path.dirname(p))
    known_dirs = {d.lower() for d in man.get("known_dirs") or []}
    for rel in man["save_dirs"]:
        d = _path(root, rel)
        if not os.path.isdir(d):
            continue
        if full:
            attempt(rel, _rmtree, d)
            if rel.lower() in known_dirs:
                os.makedirs(d, exist_ok=True)
        else:  # เก็บเซฟ แต่ค่าตั้งเกมจำภาษาไทยไว้ เกมต้นฉบับไม่รู้จัก
            for fn in os.listdir(d):
                if os.path.splitext(fn)[0].lower() == "config":
                    attempt(fn, _remove, os.path.join(d, fn))
    for item in man.get("saves", []):  # เซฟที่แถมมากับเกมต้นฉบับ
        if full or not os.path.exists(_path(root, item["rel"])):
            attempt(item["rel"], restore, item)
    if full and man.get("nw_profile") and appdata:
        d = os.path.join(appdata, man["nw_profile"])
        if os.path.isdir(os.path.join(d, "User Data")):  # ยืนยันว่าเป็นโปรไฟล์ของ NW.js จริง
            attempt(man["nw_profile"], _rmtree, d)
    if not errors:  # ไฟล์ยืนยันตัวตนลบท้ายสุด: ถ้ามีอะไรค้าง สั่งถอนซ้ำได้
        p = _path(root, man["marker"])
        attempt(man["marker"], _remove, p)
        touched.add(os.path.dirname(p))
    for d in sorted(touched, key=len, reverse=True):
        while len(d) > len(root) and os.path.isdir(d) and not os.listdir(d) \
                and os.path.relpath(d, root).replace("\\", "/").lower() not in known_dirs:
            os.rmdir(d)
            d = os.path.dirname(d)
    return errors


def delete_self(exe):
    """ลบ .exe หลังโปรแกรมปิด; ส่งพาธผ่าน environment จึงรองรับชื่อโฟลเดอร์ทุกภาษา และเลิกเองใน 60 วินาที"""
    cmd = 'for /l %i in (1,1,60) do @if exist "%ATF_SELF%" (del /f /q "%ATF_SELF%" >nul 2>&1 & ping 127.0.0.1 -n 2 >nul)'
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
    subprocess.Popen("cmd.exe /d /c " + cmd, env=dict(env, ATF_SELF=exe), cwd=os.environ.get("TEMP") or None,
                     creationflags=0x08000000, close_fds=True)  # CREATE_NO_WINDOW


def main():
    frozen = getattr(sys, "frozen", False)
    exe = os.path.abspath(sys.executable if frozen else __file__)
    bundle = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(exe)), "restore_bundle")
    root = os.path.dirname(exe)
    silent = "--silent-full" in sys.argv

    def box(text, flags):
        return YES if silent else ctypes.windll.user32.MessageBoxW(0, text, title, flags | 0x40000)  # TOPMOST

    title = "ถอนแพตช์ภาษาไทย"
    with open(os.path.join(bundle, "restore_manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    title += " - " + man["game_name"]
    if not is_installed(root, man):
        box("ไม่พบแพตช์ภาษาไทยในโฟลเดอร์นี้\nวางไฟล์นี้ไว้ในโฟลเดอร์เกม (ข้าง Game.exe) แล้วเปิดใหม่", 0x10)
        return 1
    ans = box("ปิดเกมก่อนดำเนินการ\n\n"
              "ใช่ = คืนเกมเหมือนเพิ่งติดตั้งใหม่ (ลบแพตช์ เซฟ และค่าตั้งเกมทั้งหมด)\n"
              "ไม่ใช่ = ลบเฉพาะแพตช์ เก็บเซฟไว้ (ค่าตั้งเกมกลับเป็นค่าเริ่มต้น)\n"
              "ยกเลิก = ไม่ทำอะไร\n\n⚠️ เซฟที่ลบแล้วกู้คืนไม่ได้", 0x03 | 0x30 | 0x200)  # YESNOCANCEL, ปุ่มเริ่มต้น = ยกเลิก
    if ans not in (YES, NO):
        return 0
    full, extras = ans == YES, []
    if full:
        found = leftovers(root, man, skip=(exe,))
        if found and not silent:
            more = f"\n… และอีก {len(found) - 12} ไฟล์" if len(found) > 12 else ""
            if box("พบไฟล์ที่ไม่มีในเกมต้นฉบับ (เกมสร้างตอนเล่น หรือคุณใส่เพิ่มเอง):\n\n" + "\n".join(found[:12]) + more
                   + "\n\nลบไฟล์เหล่านี้ด้วยหรือไม่?", 0x04 | 0x20 | 0x100) == YES:
                extras = found
    errors = uninstall(root, bundle, man, full, extras, os.environ.get("LOCALAPPDATA", ""))
    if errors:
        box("ยังถอนไม่ครบ ปิดเกมให้สนิทแล้วเปิดไฟล์นี้อีกครั้ง\n\n" + "\n".join(errors[:10]), 0x30)
        return 1
    box("ถอนแพตช์เรียบร้อย เกมกลับเป็นต้นฉบับแล้ว\nไฟล์นี้จะลบตัวเอง (ไฟล์ .zip ของแพตช์ไม่ถูกลบ)", 0x40)
    if frozen:
        delete_self(exe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
