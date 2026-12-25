"""Zip package + uninstaller for RPG Maker: after uninstalling, the game folder must equal the original (invented game)."""
import hashlib
import json
import os
import shutil
import zipfile

import pytest

from atf.rpgm import mod_packager as mp
from atf.rpgm.assets import uninstaller as un


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def tree(root):
    return {os.path.relpath(os.path.join(d, f), root): (hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest(),
                                                        os.stat(os.path.join(d, f)).st_mtime_ns // 10**9)
            for d, _, fs in os.walk(root) for f in fs}


def make_game(root, www="www/", name="Garden Tale"):
    write(root / "Game.exe", b"MZ")
    write(root / "package.json", json.dumps({"name": name}))
    write(root / (www + "data/System.json"), json.dumps({"gameTitle": "Garden: Tale"}))
    write(root / (www + "js/plugins.js"), "var $plugins =\r\n[\r\n];\r\n")
    write(root / (www + "img/pictures/sign.rpgmvp"), b"orig")


def make_patch(out):
    p = out / "patch" / "www"
    write(p / "js/plugins.js", 'var $plugins =\n[{"name":"ATF_ThaiSupport"}];\n')
    write(p / "js/plugins/ATF_ThaiSupport.js", "//")
    write(p / "data/lang/th.json", "{}")
    write(p / "data/lang/th.json.bak_old", "{}")
    write(p / "img/pictures/sign_th.rpgmvp", b"thai")
    write(p / "fonts/ATFThai.ttf", b"font")


@pytest.fixture(params=["www/", ""], ids=["MV", "MZ"])
def proj(request, tmp_path, monkeypatch):
    def fake_build(script, bundle, dist, staging):  # the real .exe is slow: keep its bundle instead
        shutil.copytree(bundle, tmp_path / "bundle", dirs_exist_ok=True)
        write(tmp_path / "x", b"")
        shutil.copy(tmp_path / "x", os.path.join(dist, "Thai_mod_Uninstall.exe"))
    monkeypatch.setattr(mp, "build_uninstaller", fake_build)
    game, out = tmp_path / "เกม’花", tmp_path / "out"
    make_game(game, request.param)
    make_patch(out)
    man = {"output_dir": str(out), "game_data_directory": str(game / (request.param + "data"))}
    return game, out, man, request.param, tmp_path


def install_and_play(proj, zip_path):
    game, _, _, www, tmp = proj
    zipfile.ZipFile(zip_path).extractall(game)
    write(game / (www + "save/config.rpgsave"), "c")
    write(game / (www + "save/file1.rpgsave"), "s")
    write(tmp / "appdata/Garden Tale/User Data/Default/x", "x")
    os.remove(game / "Thai_mod_Uninstall.exe")  # deletes itself in real use
    return json.loads((tmp / "bundle/restore_manifest.json").read_text(encoding="utf-8")), str(tmp / "bundle"), str(tmp / "appdata")


def test_full_uninstall_equals_original(proj):
    game, out, man, www, tmp = proj
    clean = tmp / "clean"
    shutil.copytree(game, clean)
    before = tree(game)
    z = mp.build_rpgm_mod_package(man, orig_dir=str(clean))
    assert os.path.basename(z) == "Garden Tale_thai_mod (by Kotoba Works).zip"
    names = zipfile.ZipFile(z).namelist()
    assert www + "data/lang/th.json" in names and "Thai_mod_Uninstall.exe" in names and not any("bak" in n for n in names)
    rm, bundle, appdata = install_and_play(proj, z)
    write(game / "debug.log", "made while playing")
    extras = un.leftovers(str(game), rm)
    assert extras == ["debug.log"]
    assert un.is_installed(str(game), rm)
    assert un.uninstall(str(game), bundle, rm, True, extras, appdata) == []
    assert tree(game) == before
    assert sorted(str(p) for p in game.rglob("*") if p.is_dir()) == sorted(str(game / p.relative_to(clean)) for p in clean.rglob("*") if p.is_dir())
    assert not (tmp / "appdata/Garden Tale").exists()


def test_saves_shipped_with_the_game_come_back(proj):
    game, _, man, www, tmp = proj
    write(game / (www + "save/global.rpgsave"), "shipped")
    clean = tmp / "clean"
    shutil.copytree(game, clean)
    before = tree(game)
    rm, bundle, appdata = install_and_play(proj, mp.build_rpgm_mod_package(man, orig_dir=str(clean)))
    write(game / (www + "save/global.rpgsave"), "played")
    assert un.uninstall(str(game), bundle, rm, True, (), appdata) == []
    assert tree(game) == before


def test_keep_saves_removes_patch_and_config_only(proj):
    game, _, man, www, _ = proj
    before = tree(game)
    rm, bundle, appdata = install_and_play(proj, mp.build_rpgm_mod_package(man))
    assert un.leftovers(str(game), rm) == []  # unknown original listing: never guess what to delete
    assert un.uninstall(str(game), bundle, rm, False, (), appdata) == []
    left = {k: v for k, v in tree(game).items() if k not in before}
    assert list(left) == [os.path.normpath(www + "save/file1.rpgsave")]
    assert all(tree(game)[k] == v for k, v in before.items()) and os.path.isdir(os.path.join(appdata, "Garden Tale"))


def test_repack_from_a_patched_game_still_restores_the_original(proj):
    game, out, man, www, _ = proj
    original = (game / (www + "js/plugins.js")).read_bytes()
    zipfile.ZipFile(mp.build_rpgm_mod_package(man)).extractall(game)
    write(out / "patch/www/js/plugins.js", 'var $plugins =\n[{"name":"ATF_ThaiSupport","v":2}];\n')
    rm, bundle, _ = install_and_play(proj, mp.build_rpgm_mod_package(man))
    assert [m["rel"] for m in rm["modified"]] == [www + "js/plugins.js"]
    un.uninstall(str(game), bundle, rm, True)
    assert (game / (www + "js/plugins.js")).read_bytes() == original


def test_refuses_when_no_clean_original_exists(proj):
    game, _, man, www, _ = proj
    write(game / (www + "js/plugins.js"), '[{"name":"ATF_ThaiSupport"}]')
    with pytest.raises(ValueError, match="orig-dir"):
        mp.build_rpgm_mod_package(man)
    write(game / (www + "js/plugins/ATF_ThaiSupport.js"), "//")
    with pytest.raises(ValueError, match="ลงแพตช์ไว้แล้ว"):
        mp.build_rpgm_mod_package(man, orig_dir=str(game))


def test_locked_file_is_reported_and_uninstall_can_be_repeated(proj, monkeypatch):
    game, _, man, www, _ = proj
    rm, bundle, _ = install_and_play(proj, mp.build_rpgm_mod_package(man))
    real = un._remove

    def locked(p):
        if p.endswith("th.json"):
            raise PermissionError(13, "in use")
        real(p)
    monkeypatch.setattr(un, "_remove", locked)
    assert len(un.uninstall(str(game), bundle, rm, True)) == 1 and un.is_installed(str(game), rm)
    monkeypatch.setattr(un, "_remove", real)
    assert un.uninstall(str(game), bundle, rm, True) == [] and not un.is_installed(str(game), rm)


def test_shared_engine_profile_is_never_deleted(tmp_path):
    for name in ("rmmz-game", "KADOKAWA/RPGMV", "..", ""):
        write(tmp_path / "package.json", json.dumps({"name": name}))
        assert mp._nw_profile(str(tmp_path), str(tmp_path)) == ""
