import io
import json
import urllib.error

from atf.core import bridge_client as bc


def test_wait_uses_minutes_chatgpt_gives_else_backs_off():
    thai = json.dumps({"error": {"message": "เรากำลังตรวจสอบสั้นๆ ... ลองอีกครั้งใน 29 นาที", "wait_minutes": None}})
    assert bc.rate_limit_wait_seconds(thai, 1) == 30 * 60
    assert bc.rate_limit_wait_seconds(json.dumps({"error": {"wait_minutes": 3}}), 1) == 4 * 60
    blocked = json.dumps({"error": {"message": "ChatGPT Send Button Blocked or Unresponsive."}})
    assert [bc.rate_limit_wait_seconds(blocked, n) // 60 for n in (1, 2, 3, 4, 9)] == [5, 10, 20, 30, 30]


def test_rate_limit_waits_without_using_up_retries(monkeypatch):
    calls, sleeps = [], []
    body = json.dumps({"error": {"message": "ลองอีกครั้งใน 2 นาที"}}).encode()

    class Ok:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()

    def fake_open(req, timeout=None):
        calls.append(req.full_url)
        if len([c for c in calls if c.endswith("/completions")]) <= 4:
            raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(body))
        return Ok()

    monkeypatch.setattr(bc.urllib.request, "urlopen", fake_open)
    monkeypatch.setattr(bc.time, "sleep", sleeps.append)
    assert bc.call_chatgpt_api("hi", max_retries=1) == "ok"
    assert sleeps == [180] * 4


def test_userscript_reads_lock_wait_from_minutes_hours_and_clock_time():
    import os
    import shutil
    import subprocess
    import pytest
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    here = os.path.dirname(__file__)
    script = os.path.join(here, "..", "src", "atf", "tools", "atf_chatgpt_userscript.user.js")
    r = subprocess.run([node, os.path.join(here, "js", "lock_wait_test.js"), script], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr


def test_bridge_spaces_prompts_by_min_interval(monkeypatch):
    from atf.tools import chatgpt_bridge_server as srv
    clock = [1000.0]
    slept = []
    monkeypatch.setattr(srv, "MIN_PROMPT_INTERVAL", 55.0)
    monkeypatch.setitem(srv._PACE, "last", 0.0)
    now = lambda: clock[0]
    sleep = lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s))
    assert srv.wait_for_send_slot(now, sleep) == 0  # ครั้งแรกไม่รอ
    clock[0] += 20  # คำตอบกลับมาใน 20 วินาที
    assert srv.wait_for_send_slot(now, sleep) == 35
    clock[0] += 90  # ว่างนานกว่าช่วงหน่วงแล้ว
    assert srv.wait_for_send_slot(now, sleep) == 0 and slept == [35]
