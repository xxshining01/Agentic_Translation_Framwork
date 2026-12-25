#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ChatGPT Web Bridge client ที่ทุก Stage ใช้ร่วมกัน (ADR-038 ขั้น 3)

ไม่มี timeout ฝั่งคำตอบ (RULE_SYSTEM_PRINCIPLES: No Timeout) และ retry ไม่จำกัดโดยค่าเริ่มต้น (No Skip);
ส่ง max_retries เมื่อผู้เรียกมีทางกู้เอง (เช่น triad หั่นครึ่ง Batch)
"""
import json
import re
import time
import urllib.error
import urllib.request
from typing import Optional, Tuple

DEFAULT_BRIDGE_URL = "http://127.0.0.1:8765"


def check_bridge_status(bridge_url: str = DEFAULT_BRIDGE_URL) -> Tuple[bool, bool]:
    """คืน (server_online, userscript_connected)"""
    try:
        with urllib.request.urlopen(f"{bridge_url}/bridge/status", timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("status") == "online", bool(data.get("userscript_connected"))
    except Exception:
        return False, False


def wait_for_bridge_ready(bridge_url: str = DEFAULT_BRIDGE_URL) -> bool:
    """รอจน Bridge Server และ Userscript พร้อม (ไม่มี timeout)"""
    first_notify = True
    while True:
        server_ok, script_ok = check_bridge_status(bridge_url)
        if server_ok and script_ok:
            print(f"🌐 [ChatGPT Bridge Online] {bridge_url} พร้อมใช้งาน\n")
            return True
        if first_notify:
            print("\n" + "=" * 80)
            if not server_ok:
                print("⏳ [Waiting for ChatGPT Bridge Server]")
                print(f"   ไม่พบ Bridge Server ที่ทำงานบน {bridge_url}")
                print("   👉 กรุณาเปิด Terminal อีกหน้าต่าง แล้วรันคำสั่ง:")
                print("      python atf.py bridge")
                print("   👉 จากนั้นเปิดเบราว์เซอร์ไปที่ https://chatgpt.com")
            else:
                print("⏳ [Waiting for ChatGPT Userscript Connection]")
                print("   Bridge Server ทำงานแล้ว แต่ยังไม่พบการเชื่อมต่อจากหน้าเว็บ ChatGPT")
                print("   👉 กรุณาเปิดเบราว์เซอร์ไปที่ https://chatgpt.com")
                print("   👉 ตรวจสอบว่าเปิดใช้งาน Tampermonkey Userscript (ATF ChatGPT Web Bridge)")
            print("   (ระบบกำลังรอสัญญาณ Heartbeat จากเบราว์เซอร์อัตโนมัติ...)")
            print("=" * 80 + "\n")
            first_notify = False
        time.sleep(2.0)


def trigger_new_chat(bridge_url: str = DEFAULT_BRIDGE_URL) -> None:
    """เปิด New Chat บน ChatGPT Web เพื่อล้าง Context เก่า; ล้มเหลวได้โดยไม่หยุดงาน"""
    try:
        req = urllib.request.Request(f"{bridge_url}/v1/bridge/new_chat", data=b"{}",
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()
        print("    [🧹] New Chat initialized. Context refreshed.")
        time.sleep(2.0)
    except Exception as e:
        print(f"    [!] Warning opening new chat: {e}")


def rate_limit_wait_seconds(body: str, times: int) -> int:
    """เวลารอเมื่อโดน 429: ใช้ตัวเลขนาทีที่ ChatGPT บอก (+1 นาที) ไม่งั้น 5, 10, 20, 30 นาที"""
    try:
        err = json.loads(body).get("error", {})
        body, minutes = str(err.get("message") or body), err.get("wait_minutes")
    except (ValueError, AttributeError):
        minutes = None
    m = re.search(r"(\d+)\s*(?:นาที|minutes?|mins?\b)", body, re.IGNORECASE)
    minutes = minutes or (int(m.group(1)) if m else 0)
    return int(minutes + 1) * 60 if minutes else min(5 * 2 ** (times - 1), 30) * 60


def call_chatgpt_api(prompt: str, system_prompt: str = "", bridge_url: str = DEFAULT_BRIDGE_URL,
                     max_retries: Optional[int] = None) -> str:
    """ส่งพร็อมพ์ผ่าน /v1/chat/completions แล้วคืนข้อความตอบ (ไม่ว่าง)
    ทุกความล้มเหลวจะสั่ง Emergency New Chat ก่อนลองใหม่; max_retries=None = ลองไม่จำกัด"""
    messages = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + \
               [{"role": "user", "content": prompt}]
    payload = json.dumps({"model": "chatgpt-web", "messages": messages}).encode("utf-8")
    attempt = limited_waits = 0
    while True:
        attempt += 1
        wait_time = 5
        try:
            req = urllib.request.Request(f"{bridge_url}/v1/chat/completions", data=payload,
                                         headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=None) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            choices = data.get("choices") or []
            if not (choices and isinstance(choices[0].get("message"), dict)):
                raise RuntimeError(f"Unexpected response schema from Bridge: {str(data)[:300]}")
            content = choices[0]["message"].get("content") or ""
            if data.get("chat_limit_reached"):  # ห้องนี้เต็มแล้ว: เปิดห้องใหม่ไว้ให้คำขอถัดไป
                print("🔄 [Bridge] ตรวจพบ Message Limit/บริบทเต็ม -> เปิด New Chat ล่วงหน้า")
                trigger_new_chat(bridge_url)
            if content.strip():
                return content
            raise ValueError("ChatGPT ส่งกลับข้อความว่างเปล่า")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")
            err = f"HTTP {e.code}: {body[:300]}"
            wait_time = 10
            if e.code == 429:
                # ChatGPT ล็อกบัญชีชั่วคราว: รอจนปลดล็อก ไม่นับเป็นความล้มเหลว (ไม่งั้น batch ถูกหั่น/ยิงซ้ำระหว่างโดนล็อก)
                limited_waits += 1
                wait_time = rate_limit_wait_seconds(body, limited_waits)
                attempt -= 1
                print(f"⏳ [Bridge] ChatGPT จำกัดการใช้งาน: {err[:200]}\n   👉 รอ {wait_time // 60} นาทีแล้วลองใหม่ (กดหยุดได้ งานที่เสร็จแล้วยังอยู่)")
                time.sleep(wait_time)
                continue
            limited_waits = 0
        except Exception as e:
            err = str(e)
        print(f"⚠️ [Bridge Error] ครั้งที่ {attempt}{'/' + str(max_retries) if max_retries else ''}: {err}")
        if max_retries and attempt >= max_retries:
            raise RuntimeError(f"ChatGPT Web Bridge ไม่สามารถส่งคำตอบได้หลังจากลอง {max_retries} ครั้ง ({err})")
        print(f"   👉 Emergency New Chat แล้วรอ {wait_time} วินาทีก่อนลองใหม่...")
        trigger_new_chat(bridge_url)
        time.sleep(wait_time)
