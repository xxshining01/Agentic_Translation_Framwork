"""แพ็กแพตช์ RPG Maker MV/MZ เป็น .zip (แตกทับโฟลเดอร์เกมได้ทันที) พร้อม Thai_mod_Uninstall.exe ที่คืนเกมเป็นต้นฉบับ

ไฟล์ต้นฉบับที่ต้องคืน เก็บถาวรไว้ใน <output_dir>/backups/rpgm_original/ ตั้งแต่ครั้งแรกที่แพ็ก
"""
import hashlib
import json
import os
import re
import shutil
from typing import Any, Dict, List, Optional, Tuple

from atf.core.jsonio import load_json_safe
from atf.core.mod_zip import build_uninstaller, zip_folder
from atf.rpgm.lang_table import CREDITS_IMAGE, RUNTIME_PLUGIN

SHARED_NW_NAMES = {"", "rmmz-game", "kadokawa/rpgmv"}  # ชื่อเริ่มต้นของเอนจิน: หลายเกมใช้โปรไฟล์เดียวกัน ห้ามลบ
SKIP = re.compile(r"\.(bak|tmp|backup)", re.I)


def _read(p: str) -> bytes:
    with open(p, "rb") as f:
        return f.read()


def _walk(root: str) -> List[str]:
    return sorted(os.path.relpath(os.path.join(d, f), root).replace("\\", "/") for d, _, fs in os.walk(root) for f in fs)


def game_layout(data_dir: str) -> Tuple[str, str, str]:
    """(โฟลเดอร์ที่มี Game.exe, โฟลเดอร์ www, คำนำหน้า "www/" หรือ "" สำหรับ MZ)"""
    www = os.path.dirname(os.path.abspath(data_dir))
    return (os.path.dirname(www), www, "www/") if os.path.basename(www).lower() == "www" else (www, www, "")


def game_title(www: str, root: str) -> str:
    title = str((load_json_safe(os.path.join(www, "data", "System.json")) or {}).get("gameTitle") or "") or os.path.basename(root)
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", title).strip(" .") or "Game"


def _nw_profile(root: str, www: str) -> str:
    for d in (root, www):
        name = str((load_json_safe(os.path.join(d, "package.json")) or {}).get("name") or "").strip()
        if name:
            safe = name.lower() not in SHARED_NW_NAMES and not re.search(r'[<>:"/\\|?*]|^\.+$', name)
            return name if safe else ""
    return ""


def _is_generated(rel: str, lang: str, font: str, patch_www: str) -> bool:
    """ไฟล์ที่ ATF สร้างขึ้นเองเสมอ ไม่เคยเป็นของเกม (แม้พบในเกมที่ลงแพตช์ไว้แล้ว)"""
    stem = os.path.splitext(rel)[0]
    return rel in (f"js/plugins/{RUNTIME_PLUGIN}.js", CREDITS_IMAGE, f"data/lang/{lang}.json", f"fonts/{font}") \
        or (rel.startswith("img/") and stem.endswith("_" + lang))


def _backup_item(files_dir: str, rel: str) -> Dict[str, Any]:
    p = os.path.join(files_dir, *rel.split("/"))
    return {"rel": rel, "sha256": hashlib.sha256(_read(p)).hexdigest(), "mtime_ns": os.stat(p).st_mtime_ns}


def collect_originals(patch_www: str, data_dir: str, store: str, lang: str, font: str, orig_dir: str = "") -> Dict[str, Any]:
    """แยกไฟล์ในแพตช์เป็น added (ลบตอนถอน) กับ modified (คืนต้นฉบับ) และสำรองต้นฉบับลง store"""
    root, www, prefix = game_layout(data_dir)
    marker = f"{prefix}js/plugins/{RUNTIME_PLUGIN}.js"
    files_dir, listing = os.path.join(store, "files"), os.path.join(store, "listing.json")
    if orig_dir:
        if os.path.exists(os.path.join(orig_dir, *marker.split("/"))):
            raise ValueError(f"เกมใน {orig_dir} ลงแพตช์ไว้แล้ว ใช้เป็นต้นฉบับไม่ได้ (แตกไฟล์เกมใหม่ที่ยังไม่เคยเปิด)")
        if not os.path.isdir(os.path.join(orig_dir, *(prefix + "data").split("/"))):
            raise ValueError(f"ไม่พบ {prefix}data ใน {orig_dir} (เลือกโฟลเดอร์ที่มี Game.exe)")
        known = _walk(orig_dir)
        dirs = sorted(os.path.relpath(os.path.join(d, x), orig_dir).replace("\\", "/") for d, ds, _ in os.walk(orig_dir) for x in ds)
        shutil.rmtree(files_dir, ignore_errors=True)
        os.makedirs(store, exist_ok=True)
        for r in [r for r in known if r.lower().startswith(prefix + "save/")]:
            print(f"⚠️ เกมต้นฉบับมีไฟล์เซฟ {r}: จะฝังในตัวถอนเพื่อคืนให้ผู้เล่น ถ้าเป็นเซฟของคุณเอง แปลว่าเกมนี้เคยเปิดแล้ว ให้ใช้เกมที่แตกใหม่")
            os.makedirs(os.path.dirname(os.path.join(files_dir, *r.split("/"))), exist_ok=True)
            shutil.copy2(os.path.join(orig_dir, *r.split("/")), os.path.join(files_dir, *r.split("/")))
        with open(listing, "w", encoding="utf-8") as f:
            json.dump({"files": known, "dirs": dirs}, f, ensure_ascii=False)
    added, modified = [], []
    for rel in _walk(patch_www):
        if SKIP.search(os.path.basename(rel)):
            continue
        full_rel = prefix + rel
        saved = os.path.join(files_dir, *full_rel.split("/"))
        src = os.path.join(orig_dir or root, *full_rel.split("/"))
        if not os.path.exists(src) or (not orig_dir and _is_generated(rel, lang, font, patch_www)):
            added.append(full_rel)
            continue
        cur = _read(src)
        patched = not orig_dir and (cur == _read(os.path.join(patch_www, *rel.split("/")))
                                    or (rel.endswith(".js") and RUNTIME_PLUGIN.encode() in cur))
        if patched and not os.path.exists(saved):
            raise ValueError(f"{full_rel} ในโฟลเดอร์เกมถูกแพตช์ไปแล้ว และไม่มีต้นฉบับสำรองไว้: ระบุ --orig-dir เป็นเกมที่แตกใหม่ ยังไม่เคยลงแพตช์")
        if not patched:
            os.makedirs(os.path.dirname(saved), exist_ok=True)
            shutil.copy2(src, saved)
        modified.append(_backup_item(files_dir, full_rel))
    known = load_json_safe(listing) or {} if os.path.exists(listing) else {}
    saves = [_backup_item(files_dir, r) for r in _walk(files_dir) if r.lower().startswith(prefix + "save/")]
    return {"marker": marker, "added": added, "modified": modified, "saves": saves, "save_dirs": [prefix + "save"],
            "nw_profile": _nw_profile(orig_dir or root, os.path.join(orig_dir, prefix) if orig_dir else www),
            "known_files": known.get("files"), "known_dirs": known.get("dirs")}


def build_rpgm_mod_package(manifest: Dict[str, Any], lang: str = "th", font: str = "ATFThai.ttf", orig_dir: Optional[str] = None) -> str:
    out_dir, data_dir = manifest["output_dir"], manifest["game_data_directory"]
    patch_www = os.path.join(out_dir, "patch", "www")
    root, www, prefix = game_layout(data_dir)
    store = os.path.join(out_dir, "backups", "rpgm_original")
    man = collect_originals(patch_www, data_dir, store, lang, font, os.path.abspath(orig_dir) if orig_dir else "")
    man["game_name"] = game_title(www, root)
    if man["marker"] not in man["added"]:
        raise ValueError("ยังไม่มีปลั๊กอินภาษาไทยใน patch (รัน python atf.py rpgm export-lang ก่อน)")

    pkg, staging = os.path.join(out_dir, "mod_package"), os.path.join(out_dir, "_uninstaller_build")
    for d in (pkg, staging):
        if os.path.exists(d):
            shutil.rmtree(d)
    bundle = os.path.join(staging, "restore_bundle")
    os.makedirs(os.path.join(bundle, "originals"))
    for i, m in enumerate(man["modified"] + man["saves"]):
        m["backup"] = f"{i:05d}.bin"
        shutil.copyfile(os.path.join(store, "files", *m["rel"].split("/")), os.path.join(bundle, "originals", m["backup"]))
    with open(os.path.join(bundle, "restore_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False)
    for rel in man["added"] + [m["rel"] for m in man["modified"]]:
        dst = os.path.join(pkg, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(patch_www, *rel[len(prefix):].split("/")), dst)
    print("🔨 กำลังสร้าง Thai_mod_Uninstall.exe (ราว 1 นาที)...", flush=True)
    script = os.path.join(staging, "uninstaller.py")
    shutil.copyfile(os.path.join(os.path.dirname(__file__), "assets", "uninstaller.py"), script)
    build_uninstaller(script, bundle, pkg, staging)
    shutil.rmtree(staging, ignore_errors=True)
    zip_path = zip_folder(pkg, os.path.join(out_dir, f"{man['game_name']}_thai_mod (by Kotoba Works).zip"))
    print(f"📦 เพิ่มไฟล์ {len(man['added'])} | แก้ไฟล์เกม {len(man['modified'])} (มีต้นฉบับใน uninstaller) -> {zip_path}")
    if not man["known_files"]:
        print("⚠️ ไม่มีรายการไฟล์ต้นฉบับ: ตัวถอนคืนไฟล์เกม ลบเซฟและค่าตั้งได้ แต่ไม่รู้จักไฟล์อื่นที่เกมสร้างตอนเล่น -> ระบุ --orig-dir <เกมที่แตกใหม่ ยังไม่เคยเปิด> 1 ครั้ง")
    if not man["nw_profile"]:
        print("ℹ️ เกมนี้ใช้ชื่อโปรไฟล์เริ่มต้นร่วมกับเกมอื่น: ตัวถอนจะไม่ลบ cache ใน LOCALAPPDATA")
    if f"{prefix}fonts/{font}" not in man["added"] and not os.path.exists(os.path.join(www, "fonts", font)):
        print(f"⚠️ ไม่มี fonts/{font} ในแพตช์: เกมจะใช้ฟอนต์สำรองของเครื่อง (วางฟอนต์ใน patch/www/fonts แล้วแพ็กใหม่)")
    return zip_path
