#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RPG Maker MV/MZ: ภาพที่มีตัวอักษร -> แก้ใน Photoshop -> แสดงเฉพาะตอนเล่นภาษาไทย
================================================================================
`--scan` : ถอดภาพ (www/img, ถอดรหัส .rpgmvp ให้) ที่มีตัวอักษรไปที่ `<output_dir>/images_for_photoshop/img/...png`
           - ภาพที่เกมมีรุ่นภาษาอื่นอยู่แล้ว (เช่น `card.rpgmvp` + `card_en.rpgmvp`) = มีตัวอักษรแน่นอน
           - ภาพอื่น: ใช้ OCR หาอักษรญี่ปุ่น/จีน (ต้องมี RapidOCR: `pip install rapidocr_onnxruntime`)
           - ไม่เขียนทับไฟล์ที่มีอยู่แล้ว (อาจเป็นงานที่แก้ไปแล้ว)
`--push` : ภาพใน images_for_photoshop ที่ต่างจากต้นฉบับ -> `<output_dir>/patch/www/img/.../<ชื่อ>_<lang>.rpgmvp`
           (เข้ารหัสด้วยคีย์ของเกมถ้าเกมเข้ารหัสภาพ) แล้ว `rpgm export-lang` ใส่ใน `images` ของตารางภาษา
           ภาพของเกมเดิมไม่ถูกแก้: ภาษาอื่นยังเห็นภาพเดิม
ภาพที่ฝังเป็น base64 ใน data/**/*.json (เช่น ชิ้นส่วนของโมเดลอนิเมชัน) -> `images_for_photoshop/embedded/<ชื่อเลเยอร์>_<id>.png`
           ไม่แก้ไฟล์ JSON: ATF_ThaiSupport.js สลับภาพตอนเกมถอดรหัสภาพนั้น (ตาราง `embedded`)
"""
import base64
import hashlib
import io
import json
import os
import re
from typing import Dict, List, Optional

from atf.core.rpgm_image_crypto import RPGMImageCrypto

CJK = re.compile(r"[぀-ヿ㐀-鿿]")
IMG_EXT = (".rpgmvp", ".png_", ".png")
EMBEDDED_DIR = "img/atf_embedded"  # ใน patch/www
SFX_NAME = re.compile(r"文字|効果音|擬音|[ァ-ヶー][っッ]$")  # ชื่อเลเยอร์ที่บอกว่าเป็นตัวอักษรเอฟเฟกต์


def _game_key(www_dir: str) -> Optional[bytes]:
    system = os.path.join(www_dir, "data", "System.json")
    with open(system, "r", encoding="utf-8-sig") as f:
        encrypted = bool(json.load(f).get("hasEncryptedImages"))
    return RPGMImageCrypto.extract_key_from_system_json(system) if encrypted else None


def _read_png(path: str, key: Optional[bytes]) -> bytes:
    with open(path, "rb") as f:
        data = f.read()
    return RPGMImageCrypto.decrypt_bytes(data, key) if path.endswith((".rpgmvp", ".png_")) and key else data


def _images(www_dir: str) -> Dict[str, str]:
    """'img/pictures/menu/card' -> ไฟล์จริง"""
    out = {}
    for root, _, files in os.walk(os.path.join(www_dir, "img")):
        for fn in files:
            if fn.endswith(IMG_EXT):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, www_dir).replace(os.sep, "/")
                out[rel.rsplit(".", 1)[0]] = full
    return out


def _lang_variant_of(rel: str, all_rel) -> Optional[str]:
    """'img/x/card_en' -> 'img/x/card' เมื่อ card มีอยู่จริง (รุ่นภาษาอื่นของภาพเดียวกัน)"""
    m = re.match(r"(.+)_([a-z]{2,3}(?:-[A-Za-z]{2,4})?)$", rel)
    return m.group(1) if m and m.group(1) in all_rel else None


def _png_for(rel: str, out_dir: str) -> str:
    return os.path.join(out_dir, "images_for_photoshop", *rel.split("/")) + ".png"


def scan_rpgm_images(www_dir: str, out_dir: str, lang: str, min_score: float = 0.55) -> List[str]:
    key, images = _game_key(www_dir), _images(www_dir)
    variants = {v for v in (_lang_variant_of(r, images) for r in images) if v}
    lang_variants = {r for r in images if _lang_variant_of(r, images)}  # card_en เอง ไม่ต้องแก้
    picked = sorted(variants)
    try:
        from atf.core.image_text_detector import ImageTextDetector
        ocr = ImageTextDetector.get_rapidocr_engine() is not None
    except Exception:
        ocr = False
    if ocr:
        todo = [r for r in sorted(images) if not (r in variants or r in lang_variants or r.endswith("_" + lang))]
        for i, rel in enumerate(todo, 1):
            if i % 50 == 0 or i == len(todo):
                print(f"   🔎 OCR {i}/{len(todo)} ภาพ (พบ {len(picked) - len(variants)})", flush=True)
            try:
                res = ImageTextDetector.detect_text_rapidocr(_read_png(images[rel], key), min_score=min_score, cjk_source=True)
            except Exception:
                continue
            if any(CJK.search(str(line.get("text", ""))) for line in res.get("lines", [])):
                picked.append(rel)
    else:
        print("⚠️ ไม่มี RapidOCR: สแกนได้เฉพาะภาพที่เกมมีรุ่นภาษาอื่นอยู่แล้ว "
              "(ติดตั้ง `pip install rapidocr_onnxruntime` เพื่อค้นภาพที่มีอักษรญี่ปุ่นทั้งหมด)")
    written = []
    for rel in picked:
        dst = _png_for(rel, out_dir)
        if os.path.exists(dst):
            continue  # อาจเป็นภาพที่แก้แล้ว
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(_read_png(images[rel], key))
        written.append(rel)
    return written + scan_embedded_images(www_dir, out_dir)


def _embedded_key(url: str) -> str:
    """คีย์ของภาพ data: URL — ต้องคำนวณเหมือน embeddedKey() ใน ATF_ThaiSupport.js"""
    mid = len(url) // 2
    return f"{len(url)}:{url[mid:mid + 64]}"


def _embedded_images(www_dir: str) -> Dict[str, tuple]:
    """data: URL ของภาพใน data/**/*.json -> (คีย์, ชื่อเลเยอร์) ไม่รวมเฟรมวิดีโอ (ภาพที่อยู่ในลิสต์ตรงๆ)"""
    found: Dict[str, tuple] = {}

    def walk(o, name):
        if isinstance(o, dict):
            name = o["name"] if isinstance(o.get("name"), str) else name
            for v in o.values():
                if isinstance(v, str):
                    if v.startswith("data:image/") and ";base64," in v[:40]:
                        found.setdefault(v, (_embedded_key(v), name))
                else:
                    walk(v, name)
        elif isinstance(o, list):
            for v in o:
                if isinstance(v, (dict, list)):
                    walk(v, name)

    for root, _, files in os.walk(os.path.join(www_dir, "data")):
        for fn in sorted(files):
            if fn.endswith(".json"):
                with open(os.path.join(root, fn), "r", encoding="utf-8-sig") as f:
                    text = f.read()
                if "data:image/" in text:
                    try:
                        walk(json.loads(text), "")
                    except ValueError:
                        continue
    return found


def _looks_like_lettering(img) -> bool:
    """ตัวอักษรเอฟเฟกต์แบบการ์ตูน: พื้นโปร่งใส เนื้อขาวล้วน ขอบดำ (OCR อ่านตัวอักษรเอียง/ตกแต่งได้แค่ราวหนึ่งในสาม)"""
    import numpy as np
    if min(img.size) < 100:
        return False
    small = img.copy()
    small.thumbnail((400, 400))
    a = np.asarray(small)
    solid = a[..., 3] > 200
    if solid.sum() < 60 or solid.mean() > 0.9:
        return False
    rgb = a[solid][:, :3]
    white, black = (rgb.min(1) > 225).mean(), (rgb.max(1) < 45).mean()
    return white > 0.25 and black > 0.08 and white + black > 0.75


def scan_embedded_images(www_dir: str, out_dir: str) -> List[str]:
    from PIL import Image

    folder = os.path.join(out_dir, "images_for_photoshop", "embedded")
    index_path = os.path.join(folder, "index.json")
    index = {}
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            index = json.load(f)
    written, clash = [], {}
    for url, (key, name) in _embedded_images(www_dir).items():
        clash[key] = clash.get(key, 0) + 1
        try:
            img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
        except Exception:
            continue
        if not (_looks_like_lettering(img) or (SFX_NAME.search(name) and min(img.size) >= 100)):
            continue
        uid = hashlib.sha1(url.encode()).hexdigest()[:12]
        fn = re.sub(r'[\\/:*?"<>|\s]+', "_", name)[:40] + "_" + uid + ".png"
        fn = next((f for f, e in index.items() if e["id"] == uid), fn)
        dst = os.path.join(folder, fn)
        index[fn] = {"id": uid, "key": key, "size": list(img.size), "pixels": hashlib.sha1(img.tobytes()).hexdigest()}
        if not os.path.exists(dst):  # อาจเป็นภาพที่แก้แล้ว
            os.makedirs(folder, exist_ok=True)
            img.save(dst, "PNG")
            written.append("embedded/" + fn[:-4])
    index = {f: e for f, e in index.items() if clash.get(e["key"], 0) < 2}
    if index:
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(index, f, ensure_ascii=False, indent=1)
    return written


def _push_embedded(out_dir: str, lang: str) -> List[str]:
    from PIL import Image

    folder = os.path.join(out_dir, "images_for_photoshop", "embedded")
    if not os.path.exists(os.path.join(folder, "index.json")):
        return []
    with open(os.path.join(folder, "index.json"), "r", encoding="utf-8") as f:
        index = json.load(f)
    pushed = []
    for fn, e in index.items():
        edited = os.path.join(folder, fn)
        if not os.path.exists(edited):
            continue
        new = _fit(Image.open(edited).convert("RGBA"), tuple(e["size"]), True, "embedded/" + fn[:-4])
        if new is None or hashlib.sha1(new.tobytes()).hexdigest() == e["pixels"]:
            continue
        dst = os.path.join(out_dir, "patch", "www", *EMBEDDED_DIR.split("/"), f"{e['id']}_{lang}.png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        new.save(dst, "PNG")
        pushed.append("embedded/" + fn[:-4])
    return pushed


def embedded_image_map(out_dir: str, lang: str) -> Dict[str, str]:
    """`embedded` ของตารางภาษา: คีย์ของภาพที่ฝังในข้อมูลเกม -> ไฟล์ภาพภาษาไทยใน www"""
    path = os.path.join(out_dir, "images_for_photoshop", "embedded", "index.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        index = json.load(f)
    rels = {e["key"]: f"{EMBEDDED_DIR}/{e['id']}_{lang}.png" for e in index.values()}
    return {k: rel for k, rel in rels.items() if os.path.exists(os.path.join(out_dir, "patch", "www", *rel.split("/")))}


def _fit(new, size, transparent: bool, rel: str):
    """ภาพที่แก้แล้วในขนาดต้นฉบับ หรือ None ถ้าใช้ไม่ได้ (สัดส่วนผิด / พื้นหลังทึบทั้งที่ต้นฉบับโปร่งใส)"""
    from PIL import Image

    if new.size != size:
        if abs(new.width * size[1] / (new.height * size[0]) - 1) > 0.01:
            print(f"⚠️ ข้าม {rel}: สัดส่วน {new.size} ไม่ตรงกับต้นฉบับ {size}")
            return None
        print(f"   ↔️ ย่อ/ขยาย {rel}: {new.size} -> {size} (เกมวางภาพตามขนาดต้นฉบับ)")
        new = new.resize(size, Image.LANCZOS)
    if transparent and new.getextrema()[3][0] == 255:
        print(f"⚠️ ข้าม {rel}: ต้นฉบับพื้นหลังโปร่งใส แต่ภาพที่แก้ทึบทั้งภาพ (ลบพื้นหลังแล้วบันทึก PNG แบบโปร่งใส)")
        return None
    return new


def push_rpgm_images(www_dir: str, out_dir: str, lang: str) -> List[str]:
    from PIL import Image

    key, images = _game_key(www_dir), _images(www_dir)
    src_root = os.path.join(out_dir, "images_for_photoshop")
    pushed = _push_embedded(out_dir, lang)
    for root, dirs, files in os.walk(src_root):
        if root == src_root and "embedded" in dirs:
            dirs.remove("embedded")
        for fn in files:
            if not fn.lower().endswith(".png"):
                continue
            edited = os.path.join(root, fn)
            rel = os.path.relpath(edited, src_root).replace(os.sep, "/")[:-4]
            if rel not in images:
                print(f"⚠️ ข้าม {rel}: ไม่มีภาพชื่อนี้ในเกม")
                continue
            orig = Image.open(io.BytesIO(_read_png(images[rel], key))).convert("RGBA")
            new = _fit(Image.open(edited).convert("RGBA"), orig.size, orig.getextrema()[3][0] == 0, rel)
            if new is None:
                continue
            if new.tobytes() == orig.tobytes():
                continue  # ยังไม่ได้แก้
            buf = io.BytesIO()
            new.save(buf, "PNG")
            data = buf.getvalue()
            ext = ".rpgmvp" if key else ".png"
            dst = os.path.join(out_dir, "patch", "www", *(rel + "_" + lang + ext).split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(RPGMImageCrypto.encrypt_bytes(data, key) if key else data)
            pushed.append(rel)
    return pushed


def _original_names(www_dir: str) -> Dict[str, List[str]]:
    """'img/titles1/a85a' -> ['img/titles1/ชื่อเดิม'] จากตารางเปลี่ยนชื่อไฟล์ของเกม (data/*.json ที่มี {"map": {"img/..ชื่อเดิม": "ชื่อไฟล์จริง"}})
    เกมขอภาพด้วยชื่อเดิม ตารางภาษาจึงต้องมีคีย์ชื่อเดิมด้วย"""
    out: Dict[str, List[str]] = {}
    data = os.path.join(www_dir, "data")
    for fn in sorted(os.listdir(data)) if os.path.isdir(data) else []:
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(data, fn), "r", encoding="utf-8-sig") as f:
            try:
                d = json.load(f)
            except ValueError:
                continue
        names = d.get("map") if isinstance(d, dict) else None
        for old, new in names.items() if isinstance(names, dict) else []:
            if old.startswith("img/") and isinstance(new, str):
                out.setdefault(old.rsplit("/", 1)[0] + "/" + new, []).append(old)
    return out


def lang_image_map(www_dir: str, patch_dir: str, lang: str) -> Dict[str, str]:
    """`images` ของตารางภาษา: ภาพ `<ชื่อ>_<lang>` ใน patch ที่มีต้นฉบับในเกม -> ชื่อไฟล์ในโฟลเดอร์เดียวกัน
    (ภาพที่เรียกด้วย loadPicture('sub/name'): ATF_ThaiSupport.js ย้าย sub/ ไปไว้ในโฟลเดอร์ก่อนค้นตาราง)"""
    game, original = _images(www_dir), _original_names(www_dir)
    out = {}
    for rel in _images(os.path.join(patch_dir, "www")):
        base = rel[:-(len(lang) + 1)] if rel.endswith("_" + lang) else None
        if base and base in game:
            for name in [base] + original.get(base, []):
                out[name] = base.rsplit("/", 1)[-1] + "_" + lang
    return out
