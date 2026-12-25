from atf.rpgm.lang_table import CREDITS_IMAGE, write_runtime_plugin


def test_credits_are_embedded_only_on_request(tmp_path):
    src, cover, patch = tmp_path / "plugins.js", tmp_path / "cover.jpg", tmp_path / "patch"
    src.write_text("var $plugins =\n[\n];\n", encoding="utf-8")
    cover.write_bytes(b"jpg")
    out = patch / "www" / CREDITS_IMAGE
    _, js = write_runtime_plugin(str(src), str(patch), {}, str(cover))
    assert out.read_bytes() == b"jpg" and CREDITS_IMAGE in open(js, encoding="utf-8").read()
    _, js = write_runtime_plugin(str(src), str(patch), {})  # สั่งแบบทดสอบทีหลัง: เครดิตต้องหายไป
    assert not out.exists() and CREDITS_IMAGE not in open(js, encoding="utf-8").read()
