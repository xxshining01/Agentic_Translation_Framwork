import base64
import io
import json
import os

from PIL import Image, ImageDraw

from atf.rpgm.image_localizer import embedded_image_map, push_rpgm_images, scan_embedded_images


def _url(draw_color, outline):
    img = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((50, 50, 250, 150), fill=draw_color, outline=outline, width=12)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def test_embedded_lettering_is_extracted_and_mapped(tmp_path):
    www, out = tmp_path / "www", tmp_path / "out"
    os.makedirs(www / "data" / "models")
    (www / "data" / "System.json").write_text("{}", encoding="utf-8")
    text, body = _url("white", "black"), _url("pink", "red")
    (www / "data" / "models" / "a.json").write_text(
        json.dumps({"layers": [{"name": "017", "src": text}, {"name": "arm", "src": body}]}), encoding="utf-8")
    assert len(scan_embedded_images(str(www), str(out))) == 1  # เฉพาะตัวอักษร
    assert push_rpgm_images(str(www), str(out), "th") == []  # ยังไม่ได้แก้
    png = next((out / "images_for_photoshop" / "embedded").glob("*.png"))
    img = Image.open(png)
    img.paste((255, 255, 255, 255), (0, 0, 20, 20))
    img.resize((600, 400)).save(png)
    assert scan_embedded_images(str(www), str(out)) == []  # ไม่เขียนทับงานที่แก้
    assert len(push_rpgm_images(str(www), str(out), "th")) == 1
    (key, rel), = embedded_image_map(str(out), "th").items()
    mid = len(text) // 2
    assert key == f"{len(text)}:{text[mid:mid + 64]}"
    assert Image.open(out / "patch" / "www" / rel).size == (300, 200)
