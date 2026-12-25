import json

from PIL import Image

from atf.rpgm.image_localizer import lang_image_map, push_rpgm_images


def test_push_resizes_skips_opaque_and_maps_original_names(tmp_path):
    www, out = tmp_path / "www", tmp_path / "out"
    edits = out / "images_for_photoshop" / "img" / "pictures"
    for d in (www / "data", www / "img" / "pictures", edits):
        d.mkdir(parents=True)
    (www / "data" / "System.json").write_text("{}", encoding="utf-8")
    (www / "data" / "Names.json").write_text(json.dumps({"map": {"img/pictures/看板": "big"}}), encoding="utf-8")
    for name in ("big", "wide", "sfx"):
        Image.new("RGBA", (40, 20), (0, 0, 0, 0)).save(www / "img" / "pictures" / f"{name}.png")
    Image.new("RGBA", (80, 40), (255, 0, 0, 128)).save(edits / "big.png")  # ใหญ่ 2 เท่า สัดส่วนเดิม
    Image.new("RGBA", (80, 80), (255, 0, 0, 128)).save(edits / "wide.png")  # สัดส่วนผิด
    Image.new("RGB", (40, 20), (255, 0, 0)).save(edits / "sfx.png")  # พื้นหลังทึบ
    assert push_rpgm_images(str(www), str(out), "th") == ["img/pictures/big"]
    assert Image.open(out / "patch" / "www" / "img" / "pictures" / "big_th.png").size == (40, 20)
    assert lang_image_map(str(www), str(out / "patch"), "th") == {"img/pictures/big": "big_th", "img/pictures/看板": "big_th"}
