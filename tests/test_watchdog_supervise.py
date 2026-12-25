import atf.tools.atf_watchdog as wd


def _setup(monkeypatch, results):
    """results: list of (reason, progressed) returned by successive runs."""
    calls, shut, reports = [], [], []
    seq = iter(results)
    monkeypatch.setattr(wd, "load_manifest", lambda: {})
    monkeypatch.setattr(wd, "get_watchdog_log_path", lambda m: "x.log")
    monkeypatch.setattr(wd, "write_log", lambda *a, **k: None)
    monkeypatch.setattr(wd, "read_runtime_status", lambda m: {})
    monkeypatch.setattr(wd, "get_latest_activity_mtime", lambda m: 0.0)
    monkeypatch.setattr(wd.time, "sleep", lambda s: None)
    monkeypatch.setattr(wd, "write_incident_report", lambda *a, **k: reports.append(a[2]))
    monkeypatch.setattr(wd, "execute_force_shutdown", lambda *a, **k: shut.append(a[1]))
    state = {}

    def run(cmd, name, *a, **k):
        calls.append(name)
        state["r"] = next(seq)
        return (0 if state["r"][0] == "completed" else 1), state["r"][1], "", ""
    monkeypatch.setattr(wd, "_run_and_monitor_relaunch", run)
    monkeypatch.setattr(wd, "classify_stop_reason", lambda **k: (state["r"][0], "why"))
    return calls, shut, reports


def test_resume_continues_after_bridge_crash_and_keeps_machine_on(monkeypatch):
    calls, shut, _ = _setup(monkeypatch, [("api_bridge_error", True), ("completed", True)])
    assert wd.run_supervised([["translate"]], resume=True, shutdown=False) == 0
    assert calls == ["translate", "translate"] and shut == []


def test_shutdown_only_powers_off_after_crash_without_relaunch(monkeypatch):
    calls, shut, reports = _setup(monkeypatch, [("api_bridge_error", False)])
    assert wd.run_supervised([["translate"]], resume=False, shutdown=True) == 1
    assert calls == ["translate"] and len(shut) == 1 and reports == ["API_BRIDGE_ERROR"]


def test_gives_up_after_max_failures_without_progress(monkeypatch):
    calls, shut, _ = _setup(monkeypatch, [("api_bridge_error", False)] * 5)
    assert wd.run_supervised([["translate"]], resume=True, shutdown=True, max_retries=3) == 1
    assert len(calls) == 3 and len(shut) == 1


def test_next_step_runs_only_after_previous_completed(monkeypatch):
    calls, shut, _ = _setup(monkeypatch, [("completed", True), ("completed", True)])
    assert wd.run_supervised([["translate"], ["verify"]], resume=True, shutdown=True) == 0
    assert calls == ["translate", "verify"] and len(shut) == 1
    calls, _, _ = _setup(monkeypatch, [("system_crash", False)])
    assert wd.run_supervised([["translate"], ["verify"]], resume=True, shutdown=False) == 1 and calls == ["translate"]


def test_step_parsing_keeps_paths_with_spaces():
    assert wd.parse_step('["setup", "--carry", "E:\\\\My Games\\\\old"]') == ["setup", "--carry", "E:\\My Games\\old"]
    assert wd.parse_step("translate --batches 5") == ["translate", "--batches", "5"]
