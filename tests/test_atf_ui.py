import csv
import os
import subprocess
import sys

from atf.tools import atf_ui as ui


def test_every_button_calls_a_real_command():
    text = subprocess.run([sys.executable, os.path.join(ui.ROOT, "atf.py"), "--help"], capture_output=True, text=True, encoding="utf-8",
                          env=dict(os.environ, PYTHONIOENCODING="utf-8")).stdout
    names = {c[0] for cmds, _ in ui.ACTIONS.values() for c in cmds} | {ui.package_command(e, False, "")[0] for e in ("rpgm", "renpy")}
    assert all(n in text for n in names | {"setup", "bridge", "plugins", "ui"})
    assert ui.package_command("rpgm", True, "D:/x y") == ["rpgm", "package", "--with-credits", "--orig-dir", "D:/x y"]


def test_progress_counts_only_rows_shown_in_game(tmp_path):
    p = tmp_path / "t.csv"
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([["Original", "Initial", "Displayable"], ["a", "ก", "Yes"], ["b", "", "Yes"], ["c", "c", "No"], ["", "", ""]])
    assert ui.progress(str(p)) == (1, 2)


def test_new_project_needs_only_the_game_folder(tmp_path):
    from tests.test_rpgm_mod_package import make_game
    game, out, man = tmp_path / "เกม ใหม่", tmp_path / "out", tmp_path / "m" / "p.json"
    make_game(game)
    p = ui.spawn(["setup", "--auto", str(game), str(out)], str(man))
    text = p.communicate(timeout=60)[0].decode("utf-8")
    assert p.returncode == 0, text
    m = ui.load_json(str(man))
    assert m["engine"] == "rpgm" and os.path.exists(m["raw_pre_csv"]) and os.path.isdir(m["output_tlas_dir"])
    p = ui.spawn(["setup", "--auto", str(tmp_path / "none"), str(out)], str(tmp_path / "q.json"))
    assert "❌" in p.communicate(timeout=60)[0].decode("utf-8") and p.returncode == 1


def test_new_patch_finds_and_carries_previous_version_work(tmp_path):
    assert ui.game_key("BlurringtheWalls-0.7.3a-Preview3-pc") == ui.game_key("BlurringtheWalls-0.7.2a-Preview2-pc (output)") == "blurringthewalls"
    game = tmp_path / "sdk" / "Game-0.2-pc"
    old, other = tmp_path / "ATF_Output" / "Game-0.1-pc (output)", tmp_path / "ATF_Output" / "Other-0.1-pc"
    for d in (old, other):
        (d / "tlas" / "logs").mkdir(parents=True)
        (d / "processed_dialogues_v3.csv").write_text("Original,Initial\nhi,สวัสดี\n", encoding="utf-8")
    (old / "tlas" / "tlas_glossary.json").write_text("{}", encoding="utf-8")
    (old / "tlas" / "logs" / "old_run.log").write_text("x", encoding="utf-8")
    new_out = tmp_path / "sdk" / "ATF_Output" / "Game-0.2-pc"
    (new_out / "tlas").mkdir(parents=True)
    (new_out / "tlas" / "taxonomy.json").write_text("new", encoding="utf-8")
    (old / "tlas" / "taxonomy.json").write_text("old", encoding="utf-8")
    man = {"game_directory": str(game), "output_dir": str(new_out)}
    assert ui.previous_work(man, []) == str(old)
    mp = tmp_path / "m.json"
    mp.write_text(__import__("json").dumps(man), encoding="utf-8")
    p = ui.spawn(["setup", "--carry", str(old)], str(mp))
    text = p.communicate(timeout=60)[0].decode("utf-8")
    assert p.returncode == 0, text
    assert (new_out / "processed_dialogues_v3.csv").exists() and (new_out / "tlas" / "tlas_glossary.json").exists()
    assert (new_out / "tlas" / "taxonomy.json").read_text(encoding="utf-8") == "new" and not (new_out / "tlas" / "logs" / "old_run.log").exists()
    assert ui.previous_work(man, []) == str(old)  # ไม่นับโฟลเดอร์ของตัวเอง


def test_renpy_sdk_is_found_above_the_game_and_atf_files_are_not_sdk_output(tmp_path):
    from atf.renpy.pipeline import _has_sdk_tl_files, find_renpy_sdk
    game = tmp_path / "sdk" / "G-1.0" / "game"
    (game / "tl" / "Thai").mkdir(parents=True)
    man = {"renpy_game_dir": str(game)}
    assert find_renpy_sdk(man) == "" and not ui.has_renpy_sdk(man)
    exe = "renpy.exe" if os.name == "nt" else "renpy.sh"
    (tmp_path / "sdk" / exe).write_text("", encoding="utf-8")
    assert find_renpy_sdk(man) == str(tmp_path / "sdk" / exe) and ui.has_renpy_sdk(man)
    (game / "tl" / "Thai" / "atf_carried_x.rpy").write_text("", encoding="utf-8")
    assert not _has_sdk_tl_files(str(game / "tl" / "Thai"))
    (game / "tl" / "Thai" / "script.rpy").write_text("", encoding="utf-8")
    assert _has_sdk_tl_files(str(game / "tl" / "Thai"))
