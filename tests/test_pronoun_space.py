"""Calibration + stability tests for taxonomy.json['pronoun_space'] (template defaults)."""
import json
import random

import pytest

from atf.core.taxonomy_pronoun_engine import (
    DEFAULT_TEMPLATE_TAXONOMY,
    aggregate_observations,
    apply_evidence_bounds,
    resolve_from_vector,
    resolve_pair_from_observations,
    resolve_pronouns_from_taxonomy,
)

TAX = json.load(open(DEFAULT_TEMPLATE_TAXONOMY, encoding="utf-8"))


def demo(g, tg, age="ADULT", tage="ADULT", num="SINGULAR"):
    return {"speaker_gender": g, "speaker_age": age, "target_gender": tg, "target_age": tage, "target_number": num}


# (ชื่อสถานการณ์, เวกเตอร์ P/C/W/A, ผู้พูด, ผู้ฟัง, ตัว(หลัก), เรียก(หลัก), สุภาพ?)
SCENARIOS = [
    ("thug threat", {"politeness": -2, "closeness": -1, "power": 1, "attitude": -2}, "MALE", "MALE", "กู", "มึง", False),
    # ภาษาวรรณกรรม: เพื่อนสนิทใช้ ฉัน/แก, กู/มึง เหลือเฉพาะหยาบขั้นสุด (thug threat)
    ("male buddies", {"politeness": -1, "closeness": 1.5, "power": 0, "attitude": 0.5}, "MALE", "MALE", "ฉัน", "แก", False),
    ("hostile stranger", {"politeness": -1.5, "closeness": -1, "power": 0, "attitude": -2}, "MALE", "MALE", "ฉัน", "แก", False),
    ("angry woman", {"politeness": -1.2, "closeness": 0, "power": 0, "attitude": -1.5}, "FEMALE", "MALE", "ฉัน", "แก", False),
    ("husband to wife", {"politeness": -0.3, "closeness": 2, "power": 0, "attitude": 2}, "MALE", "FEMALE", "ผม", "เธอ", False),
    ("wife to husband", {"politeness": -0.3, "closeness": 2, "power": 0, "attitude": 1}, "FEMALE", "MALE", "ฉัน", "คุณ", False),
    ("male clerk to customer", {"politeness": 1, "closeness": -1, "power": -1, "attitude": 1}, "MALE", "FEMALE", "ผม", "คุณ", True),
    ("female clerk to customer", {"politeness": 1, "closeness": -1, "power": -1, "attitude": 1}, "FEMALE", "MALE", "ฉัน", "คุณ", True),
    ("boss to subordinate", {"politeness": 0, "closeness": 0, "power": 1, "attitude": 0}, "MALE", "FEMALE", "ผม", "เธอ", False),
    ("cold boss", {"politeness": -0.3, "closeness": 0, "power": 1, "attitude": -1}, "MALE", "FEMALE", "ผม", "เธอ", False),
]


@pytest.mark.parametrize("name,vec,g,tg,self_w,target_w,polite", SCENARIOS)
def test_calibration_scenarios(name, vec, g, tg, self_w, target_w, polite):
    r = resolve_from_vector(vec, demo(g, tg), TAX)
    assert (r["self_pronoun"], r["target_pronoun"], bool(r["ending_particle"])) == (self_w, target_w, polite), (name, r)
    assert r["self_options"][0] == r["self_pronoun"] and len(r["self_options"]) <= 3


def test_modern_setting_never_yields_archaic_words():
    archaic = {"ข้า", "ข้าน้อย", "เจ้า", "เอ็ง", "นายท่าน", "ฝ่าบาท"}
    rng = random.Random(7)
    for _ in range(300):
        vec = {d: rng.choice([-2, -1, 0, 1, 2]) for d in ("politeness", "closeness", "power", "attitude")}
        r = resolve_from_vector(vec, demo(rng.choice(["MALE", "FEMALE"]), rng.choice(["MALE", "FEMALE"])), TAX)
        assert not (set(r["self_options"]) | set(r["target_options"])) & archaic, (vec, r)
    fantasy = dict(TAX, setting="fantasy")
    r = resolve_from_vector({"politeness": 2, "power": -2, "closeness": -1, "attitude": 0}, demo("MALE", "MALE"), fantasy)
    assert r["target_pronoun"] in {"ฝ่าบาท", "นายท่าน", "ท่าน"}


def test_same_observations_same_result_and_order_independent():
    obs = [{"context": "CTX_PUBLIC", "vector": {"politeness": 1, "closeness": -1, "power": -1, "attitude": 0}},
           {"context": "CTX_PUBLIC", "vector": {"politeness": 0, "closeness": -1, "power": -1, "attitude": 0}},
           {"context": "CTX_PUBLIC", "vector": {"politeness": 1, "closeness": 0, "power": -1, "attitude": 1}},
           {"context": "CTX_CONFLICT", "vector": {"politeness": -2, "closeness": -1, "power": 0, "attitude": -2}}]
    a = resolve_pair_from_observations(obs, demo("MALE", "FEMALE"), [], TAX)
    b = resolve_pair_from_observations(list(reversed(obs)), demo("MALE", "FEMALE"), [], TAX)
    assert a == b
    assert a["self_pronoun"] == "ผม" and "กู" not in a["self_options"]  # ขัดแย้งฉากเดียว: ไม่พอให้เปลี่ยนคำ
    assert [m["context"] for m in a["modes"]] == ["CTX_PUBLIC", "CTX_CONFLICT"]


def test_one_noisy_scene_does_not_flip_primary():
    base = {"politeness": 1, "closeness": -1, "power": -1, "attitude": 0}
    obs = [{"context": "CTX_PUBLIC", "vector": dict(base)} for _ in range(4)]
    noisy = obs + [{"context": "CTX_PUBLIC", "vector": dict(base, politeness=-1)}]
    assert (resolve_pair_from_observations(obs, demo("MALE", "FEMALE"), [], TAX)["self_pronoun"]
            == resolve_pair_from_observations(noisy, demo("MALE", "FEMALE"), [], TAX)["self_pronoun"])
    assert aggregate_observations(noisy, TAX)[0]["confidence"]["politeness"] == 0.8


def test_evidence_cues_bound_vector_any_language():
    vec, used = apply_evidence_bounds({"politeness": 1.0}, ["てめえ、ふざけるな", "てめえ!"], TAX)
    assert vec["politeness"] <= -1.5 and used
    vec, used = apply_evidence_bounds({"politeness": -1.0}, ["Yes, sir.", "Right away, sir."], TAX)
    assert vec["politeness"] >= 0.8 and vec["power"] <= -0.5
    assert apply_evidence_bounds({"politeness": 0.0}, ["hello"], TAX) == ({"politeness": 0.0}, [])


def test_legacy_interface_and_plural_prefix():
    r = resolve_pronouns_from_taxonomy("MALE", "ADULT", "MALE", "ADULT", "PLURAL", ["ROLE_CON_ENEMY"], "INT_DISTANT", 1,
                                       affinity="AFF_HOSTILE", taxonomy=TAX)
    assert r["self_pronoun"] == "ฉัน" and r["target_pronoun"].startswith(TAX["pronoun_space"]["plural_prefix"])


def test_custom_taxonomy_words_are_respected():
    custom = {"pronoun_options": {"self": ["S1", "S2"], "target": ["T1"], "third_person": ["X1"], "ending": [""]},
              "pronoun_space": {"dimensions": TAX["pronoun_space"]["dimensions"], "prototypes": {
                  "self": {"S1": {"regions": [{"c": {"politeness": -2}, "w": {"politeness": 1}}]},
                           "S2": {"regions": [{"c": {"politeness": 2}, "w": {"politeness": 1}}]}},
                  "target": {"T1": {"regions": [{"c": {}, "w": {}}]}}}}}
    assert resolve_from_vector({"politeness": -2}, demo("MALE", "MALE"), custom)["self_pronoun"] == "S1"
    assert resolve_from_vector({"politeness": 2}, demo("MALE", "MALE"), custom)["self_pronoun"] == "S2"
    assert resolve_from_vector({"politeness": 2}, demo("MALE", "MALE"), custom)["third_person_pronoun"] == "X1"


def test_elder_target_not_called_thoe():
    vec = {"politeness": 0.3, "closeness": 0.5, "power": 0, "attitude": 0.8}
    young = resolve_from_vector(vec, demo("FEMALE", "MALE", tage="ADULT"), TAX)
    elder = resolve_from_vector(vec, demo("FEMALE", "MALE", tage="ELDER"), TAX)
    assert "เธอ" not in elder["target_options"], elder
    assert elder["target_pronoun"] != young["target_pronoun"] or young["target_pronoun"] != "เธอ"


def test_minority_rude_mode_survives_polite_line_cues():
    # เจ้าของร้าน: สุภาพตอนขายของ แต่หยาบในฉากทางเพศ -> ตัวเลือกต้องมีคำหยาบด้วย
    crude = {"politeness": -1, "closeness": -2, "power": 1, "attitude": -1}
    obs = [{"context": "CTX_INTIMATE", "vector": crude, "scene": "s1"}, {"context": "CTX_INTIMATE", "vector": crude, "scene": "s2"},
           {"context": "CTX_PUBLIC", "vector": {"politeness": 1, "closeness": 0, "power": 0, "attitude": 1}, "scene": "s0"}] + \
          [{"context": "CTX_PUBLIC", "vector": {"politeness": 1, "closeness": 0, "power": 0, "attitude": 1}, "scene": f"p{i}"} for i in range(2)]
    lines = ["そちらはわくわくスピンボールです！", "景品でございます。", "いらっしゃいませ。", "どうぞお試しください。", "前に行けメス。"]
    r = resolve_pair_from_observations(obs, demo("MALE", "FEMALE"), lines, TAX)
    assert r["modes"][0]["context"] == "CTX_PUBLIC" and r["ending_particle"]  # บทพูดส่วนใหญ่สุภาพ = โหมดหลัก
    assert set(r["target_options"]) & {"แก", "มึง"}, r["target_options"]


def test_man_is_for_non_humans_not_default_for_people():
    vec = {"politeness": -1.2, "closeness": 0, "power": 0, "attitude": -1.5}
    person = resolve_from_vector(vec, dict(demo("MALE", "MALE"), target_species="HUMAN"), TAX)
    animal = resolve_from_vector({"politeness": 0, "closeness": 0, "power": 0, "attitude": 0}, dict(demo("MALE", "MALE"), target_species="ANIMAL"), TAX)
    assert person["third_person_pronoun"] != "มัน" and animal["third_person_pronoun"] == "มัน"


def test_crude_intimacy_is_not_lover_talk():
    crude = resolve_from_vector({"politeness": -1, "closeness": 2, "power": 1, "attitude": 2}, demo("MALE", "FEMALE"), TAX)
    sweet = resolve_from_vector({"politeness": 0, "closeness": 2, "power": 0, "attitude": 2}, demo("FEMALE", "MALE"), TAX)
    assert "ตัวเอง" not in crude["target_options"] and "ตัวเอง" in sweet["target_options"]
