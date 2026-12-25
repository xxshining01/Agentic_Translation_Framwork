#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ATF UI: หน้าต่างสำหรับผู้ใช้ทั่วไป ทุกปุ่มเรียก `python atf.py ...` ตัวเดิม (ดับเบิลคลิก ATF.bat)"""
import csv
import glob
import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import urllib.request
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PROJECTS = os.path.join(ROOT, "data", "manifests")
DEFAULT_MANIFEST = os.path.join(ROOT, "data", "project_manifest.json")
STATE = os.path.join(ROOT, "data", "ui_state.json")
BRIDGE = "http://127.0.0.1:8765/bridge/status"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# การทำงาน -> (คำสั่ง atf.py ที่รันต่อกัน, ต้องใช้ ChatGPT หรือไม่)
ACTIONS: Dict[str, Tuple[List[List[str]], bool]] = {
    "prepare": ([["prepare-all"]], True),
    "names": ([["translate-glossary"]], True),
    "audit": ([["prepare-audit"]], False),
    "trial": ([["translate", "--batches", "1"]], True),
    "translate": ([["translate"]], True),
    "verify": ([["verify"]], False),
    "pronouns": ([["pronoun-report"]], False),
    "repair": ([["translate", "--repair-pronouns"]], True),
    "scan": ([["images", "--scan"]], False),
    "push": ([["images", "--push"]], False),
}


# ทำทีละขั้น (ลำดับเดียวกับ prepare-all): (ชื่อในรายการ, คำสั่ง atf.py, ต้องใช้ ChatGPT หรือไม่)
PREPARE_STEPS: List[Tuple[str, List[str], bool]] = [
    ("3a แยกฉาก", ["prepare-scenes"], False),
    ("3b อภิธานศัพท์ + สถานที่/สิ่งของ", ["prepare-glossary"], True),
    ("3h Taxonomy", ["prepare-taxonomy"], False),
    ("3d-1 ผู้พูด-ผู้ฟัง (Triad)", ["prepare-triad"], True),
    ("3c คัดตัวละครหลัก", ["prepare-whitelist"], False),
    ("3d-2 โปรไฟล์ตัวละคร", ["prepare-profiles", "--skip-bio"], False),
    ("3d-3 คำบรรยายตัวละคร", ["enrich-profiles"], True),
    ("3e ตารางสรรพนาม", ["prepare-matrix"], False),
    ("3f เสียงประกอบ/คำเฉพาะ", ["prepare-sfx-dic"], True),
    ("3g ตารางแปล", ["prepare-table"], False),
]


def package_command(engine: str, credits: bool, orig_dir: str) -> List[str]:
    cmd = ["export"] if engine == "renpy" else ["rpgm", "package"]
    return cmd + (["--with-credits"] if credits else []) + (["--orig-dir", orig_dir] if orig_dir else [])


def load_json(path: str) -> Dict[str, Any]:
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def list_projects() -> Dict[str, str]:
    """ชื่อที่แสดง -> ไฟล์ manifest"""
    out = {}
    if os.path.exists(DEFAULT_MANIFEST):
        game = load_json(DEFAULT_MANIFEST).get("game_directory") or ""
        out[f"{os.path.basename(os.path.normpath(game)) or 'โปรเจกต์'} (เดิม)"] = DEFAULT_MANIFEST
    for p in sorted(glob.glob(os.path.join(glob.escape(PROJECTS), "*.json"))):
        out[os.path.splitext(os.path.basename(p))[0]] = p
    return out


def safe_name(text: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", text).strip(" .")[:80]


def table_path(man: Dict[str, Any]) -> str:
    return next((p for p in (man.get("output_enriched_csv"), man.get("output_processed_csv")) if p and os.path.exists(p)), "")


def progress(path: str) -> Tuple[int, int]:
    """(แปลแล้ว, ทั้งหมด) นับเฉพาะแถวที่แสดงในเกม"""
    done = total = 0
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            row = {str(k).strip().lower(): v for k, v in r.items() if k}
            if not (row.get("original") or "").strip() or (row.get("displayable") or "yes").strip().lower() == "no":
                continue
            total += 1
            done += bool((row.get("initial") or "").strip())
    return done, total


def game_key(name: str) -> str:
    """ชื่อเกมไม่รวมเวอร์ชัน: 'BlurringtheWalls-0.7.3a-Preview3-pc' -> 'blurringthewalls'"""
    return re.split(r"[-_ .]+v?\d", name, maxsplit=1)[0].strip(" -_.").lower()


def previous_work(man: Dict[str, Any], manifests: List[str]) -> str:
    """ผลงานเวอร์ชันก่อนของเกมเดียวกัน (มีตารางแปล) ที่ใหม่สุด: หาใน ATF_Output ของโฟลเดอร์แม่ทุกชั้นและของโปรเจกต์อื่น"""
    out = os.path.normcase(os.path.abspath(man.get("output_dir") or ""))
    key = game_key(os.path.basename(os.path.normpath(man.get("game_directory") or "")))
    if not key:
        return ""
    roots = {os.path.dirname(out)}
    d = os.path.abspath(man.get("game_directory") or "")
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        roots.add(os.path.join(d, "ATF_Output"))
    roots |= {os.path.dirname(os.path.abspath(load_json(p).get("output_dir") or "")) for p in manifests}
    found = [c for r in roots if os.path.isdir(r) for c in glob.glob(os.path.join(glob.escape(r), "*"))
             if os.path.normcase(os.path.abspath(c)) != out and game_key(os.path.basename(c)) == key
             and os.path.exists(os.path.join(c, "processed_dialogues_v3.csv"))]
    return max(found, key=lambda c: os.path.getmtime(os.path.join(c, "processed_dialogues_v3.csv"))) if found else ""


def has_renpy_sdk(man: Dict[str, Any]) -> bool:
    exe = "renpy.exe" if os.name == "nt" else "renpy.sh"
    d = os.path.abspath(man.get("renpy_game_dir") or man.get("game_directory") or "")
    dirs = [man.get("renpy_sdk_dir") or ""]
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        dirs.append(d)
    return any(p and os.path.isfile(os.path.join(p, exe)) for p in dirs)


def newest_zip(man: Dict[str, Any]) -> str:
    out = man.get("output_dir") or ""
    zips = glob.glob(os.path.join(glob.escape(out), "*_thai_mod*.zip")) if out else []
    return max(zips, key=os.path.getmtime) if zips else ""


def bridge_state() -> str:
    """off = ยังไม่เปิดตัวเชื่อม, waiting = เปิดแล้วแต่หน้าเว็บยังไม่ต่อ, ready = พร้อม"""
    try:
        with urllib.request.urlopen(BRIDGE, timeout=1.5) as r:
            return "ready" if json.loads(r.read().decode("utf-8")).get("userscript_connected") else "waiting"
    except (OSError, ValueError):
        return "off"


def python_exe() -> str:
    """pythonw ไม่มี console: คำสั่งลูกต้องใช้ python.exe เพื่ออ่านข้อความออกมาได้"""
    p = os.path.join(os.path.dirname(sys.executable), "python.exe")
    return p if os.path.basename(sys.executable).lower() == "pythonw.exe" and os.path.exists(p) else sys.executable


def spawn(args: List[str], manifest: str) -> subprocess.Popen:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    if manifest:
        env["ATF_MANIFEST_PATH"] = manifest
    return subprocess.Popen([python_exe(), os.path.join(ROOT, "atf.py"), *args], cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)


def kill_tree(proc: Optional[subprocess.Popen]) -> None:
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)


class App:
    def __init__(self, root: tk.Tk):
        self.root, self.q = root, queue.Queue()
        self.job: Optional[subprocess.Popen] = None
        self.bridge: Optional[subprocess.Popen] = None
        self.busy = self.stopping = False
        self.bridge_now = "off"
        self.manifest_path, self.man, self.count_cache = "", {}, (None, (0, 0))
        self.state = load_json(STATE)
        self.buttons: List[ttk.Button] = []
        root.title("ATF - แปลเกมเป็นภาษาไทย")
        root.geometry("1000x760")
        root.minsize(860, 640)
        root.option_add("*Font", ("Leelawadee UI", 10))
        st = ttk.Style()
        st.configure(".", font=("Leelawadee UI", 10))
        st.configure("H.TLabel", font=("Leelawadee UI", 12, "bold"))
        st.configure("Sub.TLabel", foreground="#555555")
        st.configure("Main.TButton", font=("Leelawadee UI", 10, "bold"))
        self._build()
        self._reload_projects(self.state.get("project", ""))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self._pump)
        threading.Thread(target=self._watch_bridge, daemon=True).start()

    # ---------- หน้าจอ ----------
    def _build(self):
        top = ttk.Frame(self.root, padding=(14, 12, 14, 6))
        top.pack(fill="x")
        ttk.Label(top, text="เกม", style="H.TLabel").pack(side="left")
        self.combo = ttk.Combobox(top, state="readonly", width=48)
        self.combo.pack(side="left", padx=10)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self._select(self.combo.get()))
        self._btn(top, "+ เพิ่มเกมใหม่", self.new_project).pack(side="left")
        self._btn(top, "ตั้งค่าละเอียด", lambda: self.run([["setup"]], "ตั้งค่า")).pack(side="right")
        ttk.Button(top, text="เปิดโฟลเดอร์ผลงาน", command=lambda: self.open_dir(self.man.get("output_dir"))).pack(side="right", padx=6)

        br = ttk.Frame(self.root, padding=(14, 4))
        br.pack(fill="x")
        self.dot = tk.Label(br, text="●", fg="#c0392b")
        self.dot.pack(side="left")
        self.bridge_label = ttk.Label(br, text="ChatGPT: ยังไม่เชื่อมต่อ")
        self.bridge_label.pack(side="left", padx=6)
        self.bridge_btn = ttk.Button(br, text="เชื่อมต่อ ChatGPT", command=self.toggle_bridge)
        self.bridge_btn.pack(side="left", padx=6)

        self.steps = ttk.Frame(self.root, padding=(14, 4))
        self.steps.pack(fill="x")
        self.status: Dict[str, ttk.Label] = {}

        bar = ttk.Frame(self.root, padding=(14, 6, 14, 2))
        bar.pack(fill="x")
        self.now = ttk.Label(bar, text="พร้อมทำงาน", style="H.TLabel")
        self.now.pack(side="left")
        self.stop_btn = ttk.Button(bar, text="หยุด", command=self.stop, state="disabled")
        self.stop_btn.pack(side="right")
        # watchdog: two independent policies for the next job (not remembered: power-off must be chosen each time)
        self.wd_resume, self.wd_shutdown = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="ปิดเครื่องเมื่อจบงาน", variable=self.wd_shutdown).pack(side="right", padx=6)
        ttk.Checkbutton(bar, text="ทำต่อเองถ้าค้าง/หลุด", variable=self.wd_resume).pack(side="right", padx=6)
        self.spin = ttk.Progressbar(bar, mode="indeterminate", length=160)

        box = ttk.Frame(self.root, padding=(14, 2, 14, 12))
        box.pack(fill="both", expand=True)
        self.log = tk.Text(box, wrap="word", state="disabled", bg="#1e1e1e", fg="#e6e6e6", height=8, font=("Leelawadee UI", 9))
        sb = ttk.Scrollbar(box, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True)

    def _btn(self, parent, text, cmd, main=False):
        b = ttk.Button(parent, text=text, command=cmd, style="Main.TButton" if main else "TButton")
        self.buttons.append(b)
        return b

    def _card(self, n, key, title, desc, buttons):
        f = ttk.Frame(self.steps, padding=(10, 7), relief="solid", borderwidth=1)
        f.pack(fill="x", pady=3)
        right = ttk.Frame(f)
        right.pack(side="right")
        for i, (text, cmd) in enumerate(buttons):
            self._btn(right, text, cmd, main=i == 0).pack(side="left", padx=3)
        left = ttk.Frame(f)
        left.pack(side="left", fill="x", expand=True)
        head = ttk.Frame(left)
        head.pack(anchor="w")
        ttk.Label(head, text=f"{n}. {title}", style="H.TLabel").pack(side="left")
        self.status[key] = ttk.Label(head, text="", foreground="#1e8449")
        self.status[key].pack(side="left", padx=10)
        ttk.Label(left, text=desc, style="Sub.TLabel").pack(anchor="w")
        return left

    def _draw_steps(self):
        for w in self.steps.winfo_children():
            w.destroy()
        self.buttons = [b for b in self.buttons if b.winfo_exists()]
        if not self.man:
            ttk.Label(self.steps, text="เริ่มต้น: กด “+ เพิ่มเกมใหม่” แล้วเลือกโฟลเดอร์ที่มีไฟล์เกม (.exe)", style="H.TLabel", padding=30).pack()
            return
        renpy = self.man.get("engine") == "renpy"
        do = lambda a, label: lambda: self.action(a, label)
        prep = [("เตรียมข้อมูล", do("prepare", "เตรียมข้อมูล")), ("แปลชื่อเฉพาะ", do("names", "แปลชื่อเฉพาะ"))]
        if renpy:
            prep.append(("ตรวจสคริปต์", do("audit", "ตรวจสคริปต์")))
        left = self._card(1, "prepare", "เตรียมข้อมูล", "อ่านบทในเกม แยกฉาก ตัวละคร ผู้พูด-ผู้ฟัง (ใช้ ChatGPT, ใช้เวลานาน หยุดแล้วทำต่อได้)", prep)
        row = ttk.Frame(left)
        row.pack(anchor="w", pady=(4, 0))
        ttk.Label(row, text="ทำทีละขั้น:", style="Sub.TLabel").pack(side="left")
        step = ttk.Combobox(row, state="readonly", width=30, values=[s[0] for s in PREPARE_STEPS])
        step.current(0)
        step.pack(side="left", padx=4)
        self._btn(row, "ทำขั้นนี้", lambda: self.run_step(step.current())).pack(side="left")
        self._card(2, "translate", "แปล", "ลองแปล 1 ชุดดูผลก่อน แล้วค่อยแปลทั้งหมด หยุดเมื่อไรก็ได้ กดใหม่จะทำต่อจากเดิม",
                   [("แปลทั้งหมด / แปลต่อ", do("translate", "แปล")), ("ลองแปล 1 ชุด", do("trial", "ลองแปล"))])
        self._card(3, "check", "ตรวจงานแปล", "ดูจุดผิดก่อนทำแพตช์ ส่วน “ซ่อมสรรพนาม” จะแปลแถวที่ผิดใหม่",
                   [("ตรวจคุณภาพ", do("verify", "ตรวจคุณภาพ")), ("นับสรรพนามสลับ", do("pronouns", "นับสรรพนามสลับ")),
                    ("ซ่อมสรรพนาม", do("repair", "ซ่อมสรรพนาม"))])
        self._card(4, "images", "ภาพที่มีตัวหนังสือ (ข้ามได้)", "ดึงภาพออกมา แก้ใน Photoshop บันทึกทับชื่อเดิมขนาดเดิม แล้วนำกลับ",
                   [("นำภาพที่แก้แล้วกลับ", do("push", "นำภาพกลับ")), ("เปิดโฟลเดอร์ภาพ", lambda: self.open_dir(self._images_dir())),
                    ("ดึงภาพออก", do("scan", "ดึงภาพ"))])
        left = self._card(5, "package", "สร้างแพตช์ .zip", "ได้ไฟล์ .zip พร้อมตัวถอนการติดตั้ง แตกทับโฟลเดอร์เกมแล้วเล่นได้ทันที",
                          [("สร้าง .zip", self.package)])
        opt = ttk.Frame(left)
        opt.pack(anchor="w", pady=(4, 0))
        saved = self.state.get("orig", {}).get(self.manifest_path, "")
        self.credits, self.orig = tk.BooleanVar(value=False), tk.StringVar(value=saved)
        ttk.Checkbutton(opt, text="แสดงหน้าเครดิต (ใช้ตอนเผยแพร่)", variable=self.credits).pack(side="left")
        ttk.Label(opt, text="   เกมที่แตกใหม่ ยังไม่เคยเปิด:").pack(side="left")
        ttk.Entry(opt, textvariable=self.orig, width=26).pack(side="left", padx=4)
        ttk.Button(opt, text="เลือก", width=6, command=self.pick_orig).pack(side="left")
        self._refresh()

    # ---------- โปรเจกต์ ----------
    def _reload_projects(self, select=""):
        self.projects = list_projects()
        self.combo["values"] = list(self.projects)
        name = next((n for n, p in self.projects.items() if p == select), next(iter(self.projects), ""))
        self.combo.set(name)
        self._select(name)

    def _select(self, name):
        self.manifest_path = self.projects.get(name, "")
        self.man = load_json(self.manifest_path) if self.manifest_path else {}
        self._save_state(project=self.manifest_path)
        self._draw_steps()

    def _save_state(self, **kw):
        self.state.update(kw)
        try:
            os.makedirs(os.path.dirname(STATE), exist_ok=True)
            with open(STATE, "w", encoding="utf-8") as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
        except OSError:
            pass  # จำค่าไม่ได้ ไม่กระทบงานแปล

    def new_project(self):
        game = filedialog.askdirectory(title="เลือกโฟลเดอร์เกม (ที่มีไฟล์ .exe)")
        if not game:
            return
        name = safe_name(os.path.basename(os.path.normpath(game))) or "game"
        manifest = os.path.join(PROJECTS, name + ".json")
        if os.path.exists(manifest):
            messagebox.showinfo("มีอยู่แล้ว", f"มีโปรเจกต์ “{name}” อยู่แล้ว เลือกจากรายการด้านบนได้เลย")
            self._reload_projects(manifest)
            return
        out = os.path.join(os.path.dirname(os.path.normpath(game)), "ATF_Output", name)
        if not messagebox.askokcancel("เพิ่มเกมใหม่", f"เกม: {game}\n\nผลงานจะเก็บที่:\n{out}\n\n(ไฟล์เกมไม่ถูกแก้)"):
            return

        def done(ok):
            if ok:
                self._reload_projects(manifest)
                if self.man.get("game_plugins_js"):
                    self.run([["plugins", "--extract"]], "ดึงข้อความเมนู")
        self.run([["setup", "--auto", game, out]], "เพิ่มเกมใหม่", manifest=manifest, done=done)

    def pick_orig(self):
        p = filedialog.askdirectory(title="เลือกเกมที่แตกใหม่ ยังไม่เคยเปิดเล่น (โฟลเดอร์ที่มี .exe)")
        if p:
            self.orig.set(p)

    def _images_dir(self):
        return os.path.join(self.man.get("output_dir") or "", "images_for_photoshop")

    def open_dir(self, path):
        if path and os.path.isdir(path):
            os.startfile(path)
        else:
            messagebox.showinfo("ยังไม่มีโฟลเดอร์", "ยังไม่มีโฟลเดอร์นี้ ทำขั้นตอนก่อนหน้าก่อน")

    # ---------- สั่งงาน ----------
    def action(self, key, label):
        cmds, needs_ai = ACTIONS[key]
        if key in ("trial", "translate", "repair", "verify", "pronouns") and not table_path(self.man):
            return messagebox.showinfo("ยังไม่พร้อม", "ทำขั้นที่ 1 เตรียมข้อมูล ให้เสร็จก่อน")
        if needs_ai and self.bridge_now != "ready":
            return messagebox.showinfo("ยังไม่เชื่อมต่อ ChatGPT", "1. กด “เชื่อมต่อ ChatGPT” ด้านบน\n2. เปิด https://chatgpt.com ใน Chrome ที่ติดตั้ง "
                                       "Tampermonkey Userscript ของ ATF และล็อกอินแล้ว\n3. รอจนจุดเป็นสีเขียว แล้วกดใหม่")
        warn = {"repair": "แถวที่สรรพนามไม่ตรงกฎจะถูกล้างแล้วแปลใหม่ รวมแถวที่คุณแก้ด้วยมือ\nสำรองตารางแปลก่อน ดำเนินการต่อไหม?",
                "scan": "ดึงภาพจากเกมใหม่ ภาพที่คุณเคยลบทิ้งจากโฟลเดอร์จะกลับมา ดำเนินการต่อไหม?" if os.path.isdir(self._images_dir()) else "",
                "prepare": "เคยเตรียมข้อมูลแล้ว ทำอีกครั้งจะอัปเดตข้อมูล และใช้เวลานาน ดำเนินการต่อไหม?" if table_path(self.man) else ""}.get(key)
        if warn and not messagebox.askyesno("ยืนยัน", warn, default="no", icon="warning"):
            return
        if key == "prepare" and self.man.get("engine") == "renpy" and not os.path.isdir(self.man.get("renpy_tl_dir") or "") \
                and not has_renpy_sdk(self.man):
            sdk = filedialog.askdirectory(title="เกมยังไม่มีโฟลเดอร์แปล: เลือกโฟลเดอร์ Ren'Py SDK (ที่มี renpy.exe) เพื่อสร้างให้อัตโนมัติ")
            if not sdk:
                return
            self.man["renpy_sdk_dir"] = sdk
            with open(self.manifest_path, "w", encoding="utf-8") as f:
                json.dump(self.man, f, ensure_ascii=False, indent=2)
        prev = previous_work(self.man, list(self.projects.values())) if key == "prepare" and not table_path(self.man) else ""
        if prev and messagebox.askyesno("พบงานแปลเวอร์ชันก่อน", f"พบงานแปลของเกมนี้ที่เคยทำไว้:\n{prev}\n\n"
                                        "ใช้คำแปล ตัวละคร และอภิธานศัพท์เดิมต่อไหม? (แปลเฉพาะบทใหม่ของแพตช์นี้)\nเลือก No = เริ่มใหม่จากศูนย์"):
            cmds = [["setup", "--carry", prev]] + cmds
        self.run(cmds, label)

    def run_step(self, i):
        label, cmd, needs_ai = PREPARE_STEPS[i]
        if needs_ai and self.bridge_now != "ready":
            return messagebox.showinfo("ยังไม่เชื่อมต่อ ChatGPT", "ขั้นนี้ใช้ ChatGPT: กด “เชื่อมต่อ ChatGPT” ด้านบน แล้วรอจนจุดเป็นสีเขียว")
        self.run([cmd], label)

    def package(self):
        orig = self.orig.get().strip()
        if not table_path(self.man):
            return messagebox.showinfo("ยังไม่พร้อม", "ยังไม่มีตารางแปล ทำขั้นที่ 1 และ 2 ก่อน")
        if orig and not os.path.isdir(orig):
            return messagebox.showerror("ไม่พบโฟลเดอร์", orig)
        if not orig and not messagebox.askyesno(
                "ยังไม่ได้เลือกเกมต้นฉบับ", "ถ้าไม่เลือกเกมที่แตกใหม่ ตัวถอนจะคืนไฟล์เกมและลบเซฟได้ แต่ไม่รู้จักไฟล์อื่นที่เกมสร้างตอนเล่น\n\nทำต่อโดยไม่เลือกไหม?"):
            return
        self._save_state(orig=dict(self.state.get("orig", {}), **{self.manifest_path: orig}))

        def done(ok):
            z = newest_zip(self.man)
            if ok and z and messagebox.askyesno("เสร็จแล้ว", f"ได้ไฟล์:\n{os.path.basename(z)}\n\nเปิดโฟลเดอร์เลยไหม?"):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(z)])
        self.run([package_command(self.man.get("engine", "rpgm"), self.credits.get(), orig)], "สร้าง .zip", done=done)

    def run(self, cmds, label, manifest=None, done=None):
        if self.busy:
            return
        flags = [f for f, v in (("--resume", self.wd_resume.get()), ("--shutdown", self.wd_shutdown.get())) if v]
        if flags and manifest is None:
            if "--shutdown" in flags and not messagebox.askyesno(
                    "ปิดเครื่องเมื่อจบงาน", f"เมื่อ “{label}” จบ (เสร็จ หรือหยุดเพราะผิดพลาด) เครื่องจะปิดเองใน 60 วินาที\n"
                    "ยกเลิกได้ด้วยคำสั่ง shutdown /a\n\nดำเนินการต่อไหม?", icon="warning"):
                return
            # the watchdog starts the steps itself, in order, so it always knows the command and this project
            cmds = [["watchdog", *[a for c in cmds for a in ("--run", json.dumps(c, ensure_ascii=False))], *flags]]
        self.busy, self.stopping = True, False
        for b in self.buttons:
            b.configure(state="disabled")
        self.combo.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.now.configure(text=f"กำลังทำ: {label}")
        self.spin.pack(side="right", padx=8)
        self.spin.start(12)
        self._write(f"\n===== {label} =====\n")
        path = manifest or self.manifest_path

        def work():
            ok = True
            try:
                for c in cmds:
                    if self.stopping:
                        break
                    self.job = spawn(c, path)
                    self._read(self.job, "")
                    ok = self.job.wait() == 0
                    if not ok:
                        break
            except Exception as e:  # หน้าต่างต้องกลับมาใช้ได้เสมอ
                self.q.put(("log", f"❌ {e}\n"))
                ok = False
            self.q.put(("done", (ok and not self.stopping, label, done)))
        threading.Thread(target=work, daemon=True).start()

    def _read(self, proc, prefix):
        for raw in iter(proc.stdout.readline, b""):
            line = raw.decode("utf-8", "replace").rstrip("\r\n").split("\r")[-1]  # แถบความคืบหน้าเขียนทับด้วย \r
            self.q.put(("log", prefix + line + "\n"))

    def stop(self):
        if messagebox.askyesno("หยุด", "หยุดงานนี้ไหม? งานที่ทำเสร็จแล้วยังอยู่ กดปุ่มเดิมเพื่อทำต่อได้"):
            self.stopping = True
            kill_tree(self.job)

    def _finish(self, ok, label, done):
        self.busy, self.job = False, None
        self.spin.stop()
        self.spin.pack_forget()
        self.stop_btn.configure(state="disabled")
        self.combo.configure(state="readonly")
        for b in self.buttons:
            if b.winfo_exists():
                b.configure(state="normal")
        self.now.configure(text=f"{'✅ เสร็จ' if ok else '⏹ หยุดแล้ว' if self.stopping else '❌ ไม่สำเร็จ'}: {label}" + ("" if ok or self.stopping else " (ดูสาเหตุด้านล่าง)"))
        if self.manifest_path:
            self.man = load_json(self.manifest_path)
        self._refresh()
        if done:
            done(ok)

    # ---------- สถานะ ----------
    def _refresh(self):
        if not self.man or "prepare" not in self.status or not self.status["prepare"].winfo_exists():
            return
        table = table_path(self.man)
        enriched = bool(table and table == self.man.get("output_enriched_csv"))
        done = total = 0
        if table:
            key = (table, os.path.getmtime(table))
            if self.count_cache[0] != key:
                try:
                    self.count_cache = (key, progress(table))
                except (OSError, csv.Error):
                    self.count_cache = (None, (0, 0))
            done, total = self.count_cache[1]
        self.status["prepare"].configure(text="✅ พร้อมแปล" if enriched or (table and total) else "")
        self.status["translate"].configure(text=f"{'✅ ' if total and done == total else ''}{done:,}/{total:,} แถว ({done * 100 // total}%)" if total else "")
        z = newest_zip(self.man)
        self.status["package"].configure(text=f"✅ {os.path.basename(z)[:48]}" if z else "")

    def _watch_bridge(self):
        import time
        while True:
            self.q.put(("bridge", bridge_state()))
            time.sleep(3)

    def toggle_bridge(self):
        if self.bridge and self.bridge.poll() is None:
            if self.busy and not messagebox.askyesno("ยืนยัน", "กำลังทำงานอยู่ ปิดการเชื่อมต่อจะทำให้งานหยุดรอ ปิดไหม?"):
                return
            kill_tree(self.bridge)
            self.bridge = None
            return
        self.bridge = spawn(["bridge"], self.manifest_path)
        threading.Thread(target=self._read, args=(self.bridge, "[ChatGPT] "), daemon=True).start()

    def _show_bridge(self, state):
        self.bridge_now = state
        mine = bool(self.bridge and self.bridge.poll() is None)
        color, text = {"ready": ("#27ae60", "ChatGPT: พร้อมใช้งาน"), "waiting": ("#e67e22", "ChatGPT: รอหน้าเว็บ (เปิด chatgpt.com ที่มี Userscript ของ ATF)"),
                       "off": ("#c0392b", "ChatGPT: ยังไม่เชื่อมต่อ")}[state]
        self.dot.configure(fg=color)
        self.bridge_label.configure(text=text)
        self.bridge_btn.configure(text="ปิดการเชื่อมต่อ" if mine else "เชื่อมต่อ ChatGPT" if state == "off" else "เปิดจากหน้าต่างอื่นอยู่",
                                  state="normal" if mine or state == "off" else "disabled")

    def _write(self, text):
        at_end = self.log.yview()[1] > 0.99
        self.log.configure(state="normal")
        self.log.insert("end", text)
        extra = int(self.log.index("end-1c").split(".")[0]) - 4000
        if extra > 0:
            self.log.delete("1.0", f"{extra}.0")
        self.log.configure(state="disabled")
        if at_end:  # ผู้ใช้เลื่อนขึ้นไปอ่านอยู่: ไม่ดึงกลับ
            self.log.see("end")

    def _pump(self):
        lines = []
        try:
            for _ in range(500):
                kind, val = self.q.get_nowait()
                if kind == "log":
                    lines.append(val)
                    continue
                if lines:
                    self._write("".join(lines))
                    lines = []
                self._show_bridge(val) if kind == "bridge" else self._finish(*val)
        except queue.Empty:
            pass
        if lines:
            self._write("".join(lines))
        self.root.after(100, self._pump)

    def close(self):
        if self.busy and not messagebox.askyesno("ปิดโปรแกรม", "งานยังไม่เสร็จ ปิดแล้วงานจะหยุด (ทำต่อภายหลังได้) ปิดไหม?"):
            return
        self.stopping = True
        kill_tree(self.job)
        kill_tree(self.bridge)
        self.root.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # ตัวหนังสือคมบนจอ scaling สูง
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
