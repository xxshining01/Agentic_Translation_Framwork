"""
Glossary Scanner Module for ATF
สแกนข้อความบทสนทนาเพื่อค้นหาชื่อตัวละคร (Characters), ไอเทม (Items), สถานที่ (Places), และศัพท์ระบบ (System/Skills)
ที่ปรากฏในบทสนทนาจริง และแปลงเป็น Prompt Block เพื่อส่งให้ LLM ล็อกคำแปล 100% แบบ 1:1
"""

import os
import re
import csv
import json
import logging
from typing import Dict, List, Any, Optional, Set

from atf.core.taxonomy_pronoun_engine import format_ending_register, format_pronoun_options
from atf.core.speaker_tag_parser import (
    ALL_SPEAKER_STYLES,
    detect_speaker_tag_style,
    load_actor_id_map,
    split_speaker_and_action,
)

logger = logging.getLogger("GlossaryScanner")


def term_regex(term: str) -> re.Pattern:
    """Regex จับคำแบบไม่ชนข้างในคำอื่น (ใช้ร่วมกันทั้งตอนสกัด dic และตอนแปล เพื่อให้นับ/จับคำตรงกัน)"""
    escaped = re.escape(term)
    # 1. คำภาษาอังกฤษ/ตัวเลข: word boundary
    if re.match(r'^[A-Za-z0-9_]+$', term):
        return re.compile(rf'\b{escaped}\b', re.IGNORECASE)
    # 2. คาตาคานะล้วน (クリ, マンコ): กันชนข้างในคำอื่น เช่น クリア, ビックリ
    if re.match(r'^[\u30a1-\u30fa]+$', term):
        return re.compile(rf'(?<![\u30a1-\u30fa]){escaped}(?![\u30a1-\u30fa])', re.IGNORECASE)
    # 3. คันจิตัวเดียว (生): กันชนท้ายคำประสม เช่น 学生
    if len(term) == 1 and re.match(r'^[\u4e00-\u9fff]$', term):
        return re.compile(rf'(?<![\u4e00-\u9fff]){escaped}', re.IGNORECASE)
    # ฮิรางานะไม่กันขอบ: คำมักตามหลังคำช่วย (のせい, こんなもん) การกันขอบทำให้จับไม่เจอ ซึ่งแย่กว่าจับเกิน
    return re.compile(escaped, re.IGNORECASE)

class GlossaryScanner:
    def __init__(
        self,
        glossary_path: Optional[str] = None,
        profiles_dir: Optional[str] = None,
        matrix_path: Optional[str] = None,
        dic_glossary_path: Optional[str] = None,
        sfx_glossary_path: Optional[str] = None,
        game_data_dir: Optional[str] = None
    ):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        from atf.core.manifest_loader import get_manifest_path
        manifest_path = get_manifest_path(base_dir)
        manifest = {}
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    manifest = json.load(mf)
            except Exception:
                pass
        
        out_tlas = manifest.get("output_tlas_dir")
        if game_data_dir is None:
            game_data_dir = manifest.get("game_data_directory")

        self.actor_id_map: Dict[str, str] = load_actor_id_map(game_data_dir) if game_data_dir else {}
        self.name_to_actor_ids: Dict[str, List[str]] = {}
        for aid, aname in self.actor_id_map.items():
            self.name_to_actor_ids.setdefault(aname.lower(), []).append(aid)
        self._raw_csv_path: str = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
        self.alias_mapping_path: Optional[str] = manifest.get("output_alias_mapping_json") or (
            os.path.join(out_tlas, "alias_mapping.json") if out_tlas else None
        )
        self.speaker_actions: Dict[str, Any] = {}
        self.detected_speaker_styles: Set[str] = set()

        if glossary_path is None:
            glossary_path = manifest.get("output_glossary_json") or os.path.join(base_dir, "data", "tlas", "tlas_glossary.json")
        if profiles_dir is None:
            profiles_dir = manifest.get("output_profiles_dir") or os.path.join(base_dir, "data", "tlas", "profiles")
        if matrix_path is None:
            matrix_path = manifest.get("output_pronoun_matrix_json") or os.path.join(base_dir, "data", "tlas", "global_pronoun_matrix.json")
        if dic_glossary_path is None:
            if out_tlas and os.path.exists(os.path.join(out_tlas, "dic_glossary.json")):
                dic_glossary_path = os.path.join(out_tlas, "dic_glossary.json")
            elif os.path.exists(os.path.join(base_dir, "data", "tlas", "dic_glossary.json")):
                dic_glossary_path = os.path.join(base_dir, "data", "tlas", "dic_glossary.json")
        if sfx_glossary_path is None:
            if out_tlas and os.path.exists(os.path.join(out_tlas, "sfx_glossary.json")):
                sfx_glossary_path = os.path.join(out_tlas, "sfx_glossary.json")
            elif os.path.exists(os.path.join(base_dir, "data", "tlas", "sfx_glossary.json")):
                sfx_glossary_path = os.path.join(base_dir, "data", "tlas", "sfx_glossary.json")
            
        self.glossary_path = glossary_path
        self.profiles_dir = profiles_dir
        self.matrix_path = matrix_path
        self.dic_glossary_path = dic_glossary_path
        self.sfx_glossary_path = sfx_glossary_path
        
        self.glossary_data: Dict[str, Any] = {}
        self.characters: Dict[str, Any] = {}
        self.items: Dict[str, Any] = {}
        self.places: Dict[str, Any] = {}
        self.skills: Dict[str, Any] = {}
        self.system_ui: Dict[str, Any] = {}
        self.curated_profiles: Dict[str, Any] = {}
        self.global_pronoun_matrix: List[Dict[str, Any]] = []
        self.specific_pair_rules: List[Dict[str, Any]] = []
        self.demographic_rules: List[Dict[str, Any]] = []
        self._profile_cache: Dict[str, Any] = {}
        self.dic_glossary_data: Dict[str, Any] = {}
        self.sfx_glossary_data: Dict[str, Any] = {}
        
        # Regex map สำหรับการสแกนแบบ Whole-word case-insensitive
        self._compiled_regexes: Dict[str, List[tuple]] = {
            "Places": [],
            "Items": [],
            "Characters": [],
            "System": [],
            "Dictionary": [],
            "SFX": []
        }
        
        self.load_glossary()

    def _load_curated_profiles(self):
        """โหลดข้อมูล 26 ตัวละครหลักจาก Master_Prompt_Hybrid.md พร้อม Fallback เสมอ"""
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        prompt_path = os.path.join(base_dir, "testing files", "Master_Prompt_Hybrid.md")
        
        self.curated_profiles = {}
        if os.path.exists(prompt_path):
            try:
                with open(prompt_path, "r", encoding="utf-8") as f:
                    content = f.read()

                # สกัดบล็อก YAML ของ characters แต่ละตัวใน CHARACTER_DB
                char_blocks = re.findall(r'-\s*\{([^}]+)\}', content, re.DOTALL)
                for blk in char_blocks:
                    m_name = re.search(r'name_en:\s*"?([^,\n"]+)"?', blk)
                    if not m_name:
                        continue
                    name_raw = m_name.group(1).strip()

                    m_gen = re.search(r'gender:\s*([^\s,]+)', blk)
                    m_role = re.search(r'role:\s*"([^"]+)"', blk)
                    m_pro = re.search(r'pronoun:\s*"([^"]+)"', blk)
                    m_per = re.search(r'personality:\s*"([^"]+)"', blk)
                    m_rel = re.search(r'relations:\s*"([^"]+)"', blk)

                    gen_val = m_gen.group(1).strip() if m_gen else ""
                    gender_th = "ชาย (Male)" if gen_val.upper() in ["M", "MALE"] else ("หญิง (Female)" if gen_val.upper() in ["F", "FEMALE"] else "")

                    entry = {
                        "name": name_raw,
                        "gender": gender_th,
                        "role": m_role.group(1).strip() if m_role else "",
                        "pronoun": m_pro.group(1).strip() if m_pro else "",
                        "personality": m_per.group(1).strip() if m_per else "",
                        "relations": m_rel.group(1).strip() if m_rel else ""
                    }

                    # รองรับชื่อที่มีสแลช เช่น "Rose/Rosegirl"
                    if "/" in name_raw:
                        for sub_name in name_raw.split("/"):
                            sub_clean = sub_name.strip()
                            if sub_clean:
                                self.curated_profiles[sub_clean] = entry
                    self.curated_profiles[name_raw] = entry
            except Exception as e:
                logger.warning(f"Could not parse Master_Prompt_Hybrid.md: {e}")

    def load_glossary(self):
        """โหลดและ Pre-compile คำศัพท์ทั้งหมดจาก tlas_glossary.json พร้อม Character Profiles"""
        self._load_curated_profiles()
        if not os.path.exists(self.glossary_path):
            logger.warning(f"Glossary file not found: {self.glossary_path}")
            return

        try:
            with open(self.glossary_path, "r", encoding="utf-8") as f:
                self.glossary_data = json.load(f)
        except Exception as e:
            logger.error(f"Failed to load glossary: {e}")
            return

        self.characters = self.glossary_data.get("Characters", {})
        self.speaker_actions = self.glossary_data.get("Speaker_Actions", {})
        self.items = self.glossary_data.get("Items", {})
        self.places = self.glossary_data.get("Places", {})
        self.skills = self.glossary_data.get("Skills", {})
        self.system_ui = self.glossary_data.get("System_UI", {})

        # โหลดและผสาน alias_mapping.json (manual_aliases + confirmed_aliases) เข้า Characters อัตโนมัติ
        if self.alias_mapping_path and os.path.exists(self.alias_mapping_path):
            try:
                with open(self.alias_mapping_path, "r", encoding="utf-8-sig") as af:
                    amap = json.load(af)

                def _attach_alias_entry(canon_str: str, alias_str: str, alias_type: str = "alias", alias_th: str = ""):
                    if not canon_str or not alias_str or canon_str not in self.characters:
                        return
                    cinfo = self.characters[canon_str]
                    if not isinstance(cinfo, dict):
                        return
                    cur = cinfo.setdefault("aliases", [])
                    if not isinstance(cur, list):
                        cur = []
                        cinfo["aliases"] = cur
                    existing_lows = {
                        (x.get("name", "").lower() if isinstance(x, dict) else str(x).lower())
                        for x in cur
                    }
                    if alias_str.lower() not in existing_lows:
                        cur.append({
                            "name": alias_str,
                            "type": alias_type or "alias",
                            "th": alias_th or cinfo.get("th", ""),
                        })

                manual_map = amap.get("manual_aliases", {})
                if isinstance(manual_map, dict):
                    for m_canon, m_entries in manual_map.items():
                        if not isinstance(m_canon, str) or m_canon.startswith("_") or not isinstance(m_entries, list):
                            continue
                        for m_ent in m_entries:
                            if isinstance(m_ent, str) and m_ent.strip():
                                _attach_alias_entry(m_canon.strip(), m_ent.strip(), "manual_alias", "")
                            elif isinstance(m_ent, dict) and m_ent.get("alias"):
                                _attach_alias_entry(
                                    m_canon.strip(),
                                    str(m_ent["alias"]).strip(),
                                    str(m_ent.get("type", "manual_alias")).strip().lower(),
                                    str(m_ent.get("th", "")).strip(),
                                )

                for item in amap.get("confirmed_aliases", []):
                    if not isinstance(item, dict):
                        continue
                    _attach_alias_entry(
                        (item.get("canonical") or "").strip(),
                        (item.get("alias") or "").strip(),
                        item.get("type", "alias"),
                        item.get("th", ""),
                    )
            except Exception as e:
                logger.warning(f"Could not load alias_mapping.json: {e}")

        meta_styles = self.glossary_data.get("_metadata", {}).get("detected_speaker_styles")
        if isinstance(meta_styles, list) and meta_styles:
            self.detected_speaker_styles = set(meta_styles)
        elif self._raw_csv_path and os.path.exists(self._raw_csv_path):
            try:
                sample_texts = []
                with open(self._raw_csv_path, "r", encoding="utf-8-sig", errors="replace") as cf:
                    rdr = csv.reader(cf)
                    next(rdr, None)
                    for i, r in enumerate(rdr):
                        if r and r[0].strip():
                            sample_texts.append(r[0].strip())
                        if i >= 5000:
                            break
                self.detected_speaker_styles = detect_speaker_tag_style(sample_texts)
            except Exception:
                self.detected_speaker_styles = set(ALL_SPEAKER_STYLES)
        else:
            self.detected_speaker_styles = set(ALL_SPEAKER_STYLES)

        # โหลด Global Pronoun Matrix สากล (ถ้ามี)
        self.specific_pair_rules = []
        self.demographic_rules = []
        if self.matrix_path and os.path.exists(self.matrix_path):
            try:
                with open(self.matrix_path, "r", encoding="utf-8") as mf:
                    raw_matrix = json.load(mf)
                if isinstance(raw_matrix, dict):
                    self.specific_pair_rules = raw_matrix.get("specific_pair_rules", [])
                    self.demographic_rules = raw_matrix.get("demographic_rules", [])
                    self.global_pronoun_matrix = self.specific_pair_rules
                elif isinstance(raw_matrix, list):
                    self.specific_pair_rules = raw_matrix
                    self.demographic_rules = []
                    self.global_pronoun_matrix = raw_matrix
                logger.info(f"Loaded {len(self.specific_pair_rules)} specific pairwise rules & {len(self.demographic_rules)} demographic rules from pronoun matrix.")
            except Exception as e:
                logger.warning(f"Could not load global pronoun matrix: {e}")

        # โหลด Custom Dictionary & Adult Lexicon (dic_glossary.json)
        self.dic_glossary_data = {}
        if self.dic_glossary_path and os.path.exists(self.dic_glossary_path):
            try:
                with open(self.dic_glossary_path, "r", encoding="utf-8") as df:
                    raw_dic = json.load(df)
                    dic_content = raw_dic.get("dictionary", raw_dic)
                    self.dic_glossary_data = {k: v for k, v in dic_content.items() if not k.startswith("_")}
                logger.info(f"Loaded {len(self.dic_glossary_data)} custom dictionary/adult terms from {self.dic_glossary_path}")
            except Exception as e:
                logger.warning(f"Could not load custom dictionary: {e}")

        # โหลด Contextual SFX & Onomatopoeia (sfx_glossary.json)
        self.sfx_glossary_data = {}
        if self.sfx_glossary_path and os.path.exists(self.sfx_glossary_path):
            try:
                with open(self.sfx_glossary_path, "r", encoding="utf-8") as sf:
                    raw_sfx = json.load(sf)
                    sfx_content = raw_sfx.get("sfx_lexicon", raw_sfx.get("onomatopoeia", raw_sfx))
                    self.sfx_glossary_data = {k: v for k, v in sfx_content.items() if not k.startswith("_")}
                logger.info(f"Loaded {len(self.sfx_glossary_data)} SFX patterns from {self.sfx_glossary_path}")
            except Exception as e:
                logger.warning(f"Could not load SFX glossary: {e}")

        self._compile_patterns()
        logger.info(
            f"GlossaryScanner ready: {len(self.characters)} Characters, "
            f"{len(self.items)} Items, {len(self.places)} Places, "
            f"{len(self.dic_glossary_data)} Custom Terms, {len(self.sfx_glossary_data)} SFX Patterns, "
            f"{len(self.curated_profiles)} Curated Profiles"
        )

    def _compile_patterns(self):
        """สร้าง Regex สำหรับตรวจจับคำศัพท์แบบ Whole-word โดยเรียงจากคำยาวไปคำสั้น เพื่อป้องกัน Substring clashing"""
        # 1. Places
        places_sorted = sorted(self.places.keys(), key=len, reverse=True)
        self._compiled_regexes["Places"] = [
            (term, self._create_word_regex(term), self.places[term])
            for term in places_sorted if len(term.strip()) > 1
        ]

        # 2. Items
        items_sorted = sorted(self.items.keys(), key=len, reverse=True)
        self._compiled_regexes["Items"] = [
            (term, self._create_word_regex(term), self.items[term])
            for term in items_sorted if len(term.strip()) > 1
        ]

        # 3. Characters (รวมชื่อหลัก และ Aliases)
        char_patterns = []
        for char_name, cinfo in self.characters.items():
            if not isinstance(cinfo, dict):
                continue
            char_patterns.append((char_name, self._create_word_regex(char_name), cinfo, char_name))
            aliases = cinfo.get("aliases", [])
            if isinstance(aliases, list):
                for alias_obj in aliases:
                    if isinstance(alias_obj, dict):
                        alias_name = alias_obj.get("name", "")
                    elif isinstance(alias_obj, str):
                        alias_name = alias_obj
                    else:
                        continue
                    if alias_name and len(alias_name) > 1 and alias_name.lower() != char_name.lower():
                        char_patterns.append((alias_name, self._create_word_regex(alias_name), cinfo, char_name))
        
        char_patterns.sort(key=lambda x: len(x[0]), reverse=True)
        self._compiled_regexes["Characters"] = char_patterns

        # 4. Skills / System (เก็บไว้สำหรับการแปล Speaker Tag แต่ไม่ส่งเข้า Prompt บทสนทนา)
        sys_terms = {}
        sys_terms.update(self.skills)
        sys_terms.update(self.system_ui)
        sys_sorted = sorted(sys_terms.keys(), key=len, reverse=True)
        self._compiled_regexes["System"] = [
            (term, self._create_word_regex(term), sys_terms[term])
            for term in sys_sorted if len(term.strip()) > 2
        ]

        # 5. Custom Dictionary & Adult Lexicon (รวม variants และเรียงจากคำยาวไปสั้น)
        self._compiled_regexes["Dictionary"] = []
        if self.dic_glossary_data:
            dic_patterns = []
            for term, dinfo in self.dic_glossary_data.items():
                if not term or not term.strip():
                    continue
                dic_patterns.append((term, self._create_word_regex(term), dinfo, term))
                if isinstance(dinfo, dict):
                    for var in dinfo.get("variants", []) or []:
                        if isinstance(var, str) and var.strip() and var.strip().lower() != term.lower():
                            dic_patterns.append((var.strip(), self._create_word_regex(var.strip()), dinfo, term))
            dic_patterns.sort(key=lambda x: len(x[0]), reverse=True)
            self._compiled_regexes["Dictionary"] = dic_patterns

        # 6. SFX & Onomatopoeia (รวม variants เช่น *Sluuurp* -> *Slurp* และเรียงจากคำยาวไปสั้น)
        self._compiled_regexes["SFX"] = []
        if self.sfx_glossary_data:
            sfx_patterns = []
            for term, sinfo in self.sfx_glossary_data.items():
                if not term or not term.strip():
                    continue
                sfx_patterns.append((term, self._create_word_regex(term), sinfo, term))
                if isinstance(sinfo, dict):
                    for var in sinfo.get("variants", []) or []:
                        if isinstance(var, str) and var.strip() and var.strip().lower() != term.lower():
                            sfx_patterns.append((var.strip(), self._create_word_regex(var.strip()), sinfo, term))
            sfx_patterns.sort(key=lambda x: len(x[0]), reverse=True)
            self._compiled_regexes["SFX"] = sfx_patterns

    def _create_word_regex(self, term: str) -> re.Pattern:
        return term_regex(term)

    def scan_text(self, text: str) -> Dict[str, Dict[str, Any]]:
        """สแกนข้อความเดียวแล้วส่งคืนคำศัพท์ที่พบแยกตามหมวดหมู่"""
        return self.scan_dialogue_batch([text])

    def scan_dialogue_batch(
        self,
        dialogue_texts: List[str],
        speakers: Optional[List[str]] = None,
        listeners: Optional[List[str]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """
        สแกนรายการประโยคบทสนทนาทั้งหมดใน Batch
        ส่งคืน Dict ของคำศัพท์ที่ปรากฏจริงแยกหมวดหมู่:
        - Places: เฉพาะสถานที่ที่ปรากฏในข้อความ
        - Items: เฉพาะไอเทมที่ปรากฏในข้อความ
        - Characters: ตัวละครที่เป็น Speakers, Listener และคนที่ถูกเอ่ยถึงในข้อความ
        """
        combined_text = " \n ".join(dialogue_texts)

        # ดึง Actor Variable IDs (\N[id] และ <actor id="id"/>) ก่อนลบแท็กควบคุมเกม
        # เพื่อให้ระบบรู้จักตัวละครที่ถูกอ้างอิงผ่านตัวแปรของเอนจิน (Data-Driven จาก Actors.json 100%)
        detected_actor_ids = set(re.findall(r'\\[nN]\[(\d+)\]', combined_text))
        detected_actor_ids.update(re.findall(r'<\s*actor\s+id=["\']?(\d+)["\']?\s*/?>', combined_text, flags=re.IGNORECASE))

        # ลบ Code ควบคุมของเกมเพื่อป้องกัน Regex สับสน
        clean_text = re.sub(r'\\[a-zA-Z]+(?:\[\d+\])?', ' ', combined_text)
        clean_text = re.sub(r'<.*?>', ' ', clean_text)

        matched: Dict[str, Dict[str, Any]] = {
            "Places": {},
            "Items": {},
            "Characters": {},
            "Dictionary": {},
            "SFX": {}
        }

        # 1. สแกน Places ที่ปรากฏในข้อความ
        for term, regex, data in self._compiled_regexes["Places"]:
            if regex.search(clean_text):
                matched["Places"][term] = data

        # 2. สแกน Items ที่ปรากฏในข้อความ
        for term, regex, data in self._compiled_regexes["Items"]:
            if regex.search(clean_text):
                matched["Items"][term] = data

        # 3. สแกน Custom Dictionary & Adult Lexicon ที่ปรากฏในข้อความ (รวม variants -> canonical)
        for item in self._compiled_regexes.get("Dictionary", []):
            term, regex, data, canon_term = item if len(item) == 4 else (*item, item[0])
            if canon_term not in matched["Dictionary"] and regex.search(clean_text):
                matched["Dictionary"][canon_term] = data

        # 4. สแกน SFX & Onomatopoeia ที่ปรากฏในข้อความ (รวม variants -> canonical)
        for item in self._compiled_regexes.get("SFX", []):
            term, regex, data, canon_term = item if len(item) == 4 else (*item, item[0])
            if canon_term not in matched["SFX"] and regex.search(clean_text):
                matched["SFX"][canon_term] = data

        # 5. รวบรวมตัวละครทั้งหมดในฉาก (Speakers + Listeners + Actor Variable Tags + ผู้ถูกเอ่ยถึง)
        context_char_names = set()
        for role_list in (speakers or []), (listeners or []):
            for ch_name in role_list:
                if ch_name:
                    s_clean = ch_name.strip()
                    if s_clean in ("None", "Self", "Player", "Group", "Narrator", "System", "Untagged"):
                        continue
                    m_var = re.fullmatch(r'\\[nN]\[(\d+)\]', s_clean)
                    if m_var and m_var.group(1) in self.actor_id_map:
                        context_char_names.add(self.actor_id_map[m_var.group(1)])
                    else:
                        context_char_names.add(s_clean)

        for aid in detected_actor_ids:
            if aid in self.actor_id_map:
                context_char_names.add(self.actor_id_map[aid])

        for term, regex, data, canonical_name in self._compiled_regexes["Characters"]:
            if regex.search(clean_text):
                context_char_names.add(canonical_name)

        context_char_list = list(context_char_names)

        # เติมข้อมูล Character Profile สำหรับตัวละครแต่ละตัวที่อยู่ในบริบทของ Batch นี้
        for char_name in context_char_list:
            char_data = self.characters.get(char_name, {})
            matched["Characters"][char_name] = self._enrich_character_info(
                char_name, char_data, context_characters=context_char_list
            )

        return matched

    def _glossary_identity(self, name: str) -> Optional[Dict[str, Any]]:
        """Identity for a character without a profile, from the glossary entry (gender/age written by prepare-profiles)."""
        entry = self.characters.get(name) if isinstance(self.characters, dict) else None
        g = str((entry or {}).get("gender") or "").upper()
        g = {"ชาย": "MALE", "หญิง": "FEMALE"}.get(str((entry or {}).get("gender") or ""), g)
        if g not in ("MALE", "FEMALE"):
            return None
        return {"identity": {"gender": g, "age": str(entry.get("age") or "ADULT").upper(), "number": "SINGULAR"}}

    def get_profile(self, name: str) -> Optional[Dict[str, Any]]:
        """โหลดและ Cache ข้อมูล Character Profile จาก data/tlas/profiles/{name}.json"""
        if name in self._profile_cache:
            return self._profile_cache[name]

        pdata = None
        if self.profiles_dir and os.path.exists(self.profiles_dir):
            prof_file = os.path.join(self.profiles_dir, f"{name}.json")
            if not os.path.exists(prof_file):
                for fname in os.listdir(self.profiles_dir):
                    if fname.lower() == f"{name.lower()}.json":
                        prof_file = os.path.join(self.profiles_dir, fname)
                        break

            if os.path.exists(prof_file):
                try:
                    with open(prof_file, "r", encoding="utf-8") as pf:
                        pdata = json.load(pf)
                except Exception:
                    pass

        self._profile_cache[name] = pdata
        return pdata

    def _infer_persona(self, pdata: Dict[str, Any]) -> str:
        """วิเคราะห์ Persona Category (THUG_VULGAR, CASUAL_FRIENDLY, CALM_POLITE, CHARMING_MANIPULATIVE, ELDER_AFFECTIONATE, CHILD_POLITE)"""
        if not pdata:
            return "CALM_POLITE"
        if "demographic_persona" in pdata:
            return pdata["demographic_persona"]

        ident = pdata.get("identity", {})
        age = ident.get("age", "").upper()

        bs = pdata.get("base_state", {})
        per_tags = [x.get("tag", "") for x in bs.get("personality", []) if isinstance(x, dict)]
        hab_tags = [x.get("tag", "") for x in bs.get("speech_habit", []) if isinstance(x, dict)]
        primary_tag = per_tags[0] if per_tags else ""
        all_tags = set(per_tags + hab_tags)

        if primary_tag in ("PER_SOC_VULGAR", "PER_SOC_RUDE", "PER_SOC_ARROGANT", "PER_SOC_PEEPING") or any(
            t in all_tags for t in ("PER_SOC_VULGAR", "PER_SOC_ARROGANT", "PER_SOC_PEEPING", "SPR_SLANG", "SPR_BLUNT")
        ):
            return "THUG_VULGAR"
        if any(t in all_tags for t in ("PER_SOC_CHARMING", "PER_MIND_MANIPULATIVE", "SPR_SMOOTH_TALK")):
            return "CHARMING_MANIPULATIVE"
        if age == "CHILD":
            return "CHILD_POLITE"
        if age == "ELDER":
            return "ELDER_AFFECTIONATE"
        if primary_tag in ("PER_SOC_POLITE", "PER_VIBE_SERIOUS"):
            return "CALM_POLITE"
        if primary_tag in ("PER_SOC_CASUAL", "PER_VIBE_CHEERFUL", "PER_SOC_PLAYFUL"):
            return "CASUAL_FRIENDLY"

        return "CALM_POLITE"

    def _match_demographic_rule(self, speaker_persona: str, target_pdata: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """จับคู่ Demographic Identity (Gender, Age, Number) กับ speaker_persona ใน demographic_rules"""
        if not self.demographic_rules:
            return None

        if not target_pdata:
            for rule in self.demographic_rules:
                if rule.get("speaker_persona") == speaker_persona and rule.get("listener_match", {}).get("age") == "ADULT":
                    return rule.get("speech_style", {})
            return None

        t_ident = target_pdata.get("identity", {})
        t_gender = t_ident.get("gender", "UNKNOWN").upper()
        t_age = t_ident.get("age", "ADULT").upper()
        t_num = t_ident.get("number", "SINGULAR").upper()

        # 1. เช็กกรณีผู้ฟังเป็นพหูพจน์ (PLURAL)
        if t_num == "PLURAL":
            for rule in self.demographic_rules:
                if rule.get("speaker_persona") == speaker_persona:
                    m = rule.get("listener_match", {})
                    if m.get("number") == "PLURAL":
                        return rule.get("speech_style", {})

        # 2. เช็กคู่เพศและช่วงวัยตรงกัน (Gender + Age)
        for rule in self.demographic_rules:
            if rule.get("speaker_persona") == speaker_persona:
                m = rule.get("listener_match", {})
                if m.get("number", "SINGULAR") == t_num:
                    if m.get("gender") == t_gender and m.get("age") == t_age:
                        return rule.get("speech_style", {})

        # 3. เช็กช่วงวัย (Age Only)
        for rule in self.demographic_rules:
            if rule.get("speaker_persona") == speaker_persona:
                m = rule.get("listener_match", {})
                if m.get("number", "SINGULAR") == t_num:
                    if "age" in m and "gender" not in m and m["age"] == t_age:
                        return rule.get("speech_style", {})

        return None

    def _enrich_character_info(self, name: str, char_data: Dict[str, Any], context_characters: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        ดึงและประกอบข้อมูล Character Profile อย่างสมบูรณ์:
        - สรรพนามพื้นฐาน: แสดงเฉพาะแทนตัวเองและคำลงท้าย (ไม่ยัดเยียด target_pronoun ลงใน base)
        - ความสัมพันธ์เฉพาะคู่ (Pairwise Relationship Dynamics) กับ Listener หรือคนที่อยู่ในฉาก:
          1. จับคู่จาก Specific Rules / relationships ก่อน
          2. หากไม่มี ให้ Match จาก Identity Demographic Matrix (Gender, Age, Number) อัตโนมัติ
        """
        if context_characters is None:
            context_characters = []

        curated = self.curated_profiles.get(name, {})

        info = {
            "name": name,
            "th": char_data.get("th", name),
            "gender": curated.get("gender", ""),
            "role": curated.get("role", "") or char_data.get("role_category", ""),
            "pronoun_summary": curated.get("pronoun", ""),
            "self_pronoun": "",
            "target_pronoun": "",
            "third_person_pronoun": "",
            "ending_particle": "",
            "personality": curated.get("personality", ""),
            "relations_summary": curated.get("relations", ""),
            "pair_rules": []
        }

        # 1. ดึงจาก data/tlas/profiles/{name}.json
        pdata = self.get_profile(name)
        if not pdata and not info["gender"]:  # ไม่มี profile: บอกเพศที่ triad เห็นไว้ ให้เลือกคำแทนตัวได้ถูก
            g = ((self._glossary_identity(name) or {}).get("identity") or {}).get("gender")
            info["gender"] = {"MALE": "ชาย (Male)", "FEMALE": "หญิง (Female)"}.get(g, "")

        if pdata:
            ident = pdata.get("identity", {})
            g = ident.get("gender", "").upper()
            if not info["gender"]:
                if g == "MALE":
                    info["gender"] = "ชาย (Male)"
                elif g == "FEMALE":
                    info["gender"] = "หญิง (Female)"

            bss = pdata.get("base_speech_style", {})
            info["self_pronoun"] = bss.get("self_pronoun", "")
            info["self_options"] = bss.get("self_options") or []
            # target_pronoun และ third_person_pronoun ใน base_speech_style จะถูกเว้นว่างไว้เพื่อป้องกัน Model Drift
            info["target_pronoun"] = bss.get("target_pronoun", "")
            info["third_person_pronoun"] = bss.get("third_person_pronoun", "")
            info["ending_particle"] = bss.get("ending_particle", "")
            info["formality_level"] = int(bss.get("formality_level", 2) or 2)

            speaker_persona = self._infer_persona(pdata)
            profile_rels = pdata.get("relationships") or (pdata.get("base_state") or {}).get("relationships", [])
            rel_terms = lambda tgt: next((r.get("address_terms") or [] for r in profile_rels if r.get("target_name") == tgt), [])

            # ตรวจสอบความสัมพันธ์เฉพาะคู่กับ context_characters จาก Specific Pairwise Rules
            if self.specific_pair_rules and context_characters:
                for rule in self.specific_pair_rules:
                    tgt_name = rule.get("listener", "")
                    if rule.get("speaker") == name and (tgt_name in context_characters or tgt_name == "Self") and tgt_name != name:
                        sp = rule.get("speech_style", {})
                        if sp and not any(r["target"] == tgt_name for r in info["pair_rules"]):
                            tgt_self = sp.get("self_pronoun") or info["self_pronoun"]
                            tgt_target = sp.get("target_pronoun") or ""
                            tgt_end = sp.get("ending_particle", info["ending_particle"])
                            tgt_f = int(sp.get("formality_level", info["formality_level"]) or info["formality_level"])
                            info["pair_rules"].append({
                                "target": tgt_name,
                                "self_pronoun": tgt_self,
                                "self_options": sp.get("self_options") or [],
                                "target_pronoun": tgt_target,
                                "target_options": sp.get("target_options") or [],
                                "ending_particle": tgt_end,
                                "formality_level": tgt_f,
                                "address_terms": sp.get("address_terms") or rel_terms(tgt_name),
                            })

            # ตรวจสอบเพิ่มเติมจาก relationships ภายในตัว Profile เอง
            raw_rels = pdata.get("relationships", [])
            if not raw_rels and "base_state" in pdata:
                raw_rels = pdata.get("base_state", {}).get("relationships", [])

            for rel in raw_rels:
                tgt_name = rel.get("target_name", "")
                if (tgt_name in context_characters or tgt_name == "Self") and tgt_name != name:
                    if not any(r["target"] == tgt_name for r in info["pair_rules"]):
                        sp = rel.get("speech_style", {}) or rel.get("specific_speech", {})
                        if sp:
                            tgt_self = sp.get("self_pronoun") or info["self_pronoun"]
                            tgt_target = sp.get("target_pronoun") or ""
                            tgt_end = sp.get("ending_particle", info["ending_particle"])
                            tgt_f = int(sp.get("formality_level", info["formality_level"]) or info["formality_level"])
                            info["pair_rules"].append({
                                "target": tgt_name,
                                "self_pronoun": tgt_self,
                                "self_options": sp.get("self_options") or [],
                                "target_pronoun": tgt_target,
                                "target_options": sp.get("target_options") or [],
                                "ending_particle": tgt_end,
                                "formality_level": tgt_f,
                                "address_terms": sp.get("address_terms") or rel_terms(tgt_name),
                            })

            # ตรวจสอบตัวละครคู่สนทนาที่ยังไม่มี Pair Rule: ทำ Dynamic Identity Demographic Resolution
            if context_characters and self.demographic_rules:
                for tgt_name in context_characters:
                    if tgt_name != name and not any(r["target"] == tgt_name for r in info["pair_rules"]):
                        tgt_pdata = self.get_profile(tgt_name) or self._glossary_identity(tgt_name)
                        demo_style = self._match_demographic_rule(speaker_persona, tgt_pdata)
                        if demo_style:
                            tgt_target = demo_style.get("target_pronoun", "คุณ")
                            tgt_end = demo_style.get("ending_particle") or info["ending_particle"]
                            info["pair_rules"].append({
                                "target": tgt_name,
                                "self_pronoun": info["self_pronoun"],
                                "target_pronoun": tgt_target,
                                "ending_particle": tgt_end
                            })

        # 2. ถ้าสรรพนามยังว่าง ให้เติมจาก Curated Profiles
        if not info["self_pronoun"] and info["pronoun_summary"] and info["pronoun_summary"] != "-":
            p_parts = info["pronoun_summary"].split("(")[0].strip().split("/")
            if len(p_parts) >= 1 and p_parts[0].strip():
                info["self_pronoun"] = p_parts[0].strip()
            if len(p_parts) >= 2 and p_parts[1].strip():
                info["target_pronoun"] = p_parts[1].strip()
            if len(p_parts) >= 3 and p_parts[2].strip():
                info["third_person_pronoun"] = p_parts[2].strip()

        return info

    @staticmethod
    def _format_compact_aliases(raw_aliases: list, canonical_name: str, th_name: str) -> str:
        """
        Format aliases compactly without losing any distinct nickname/title/typo:
        - Preserves 100% of distinct aliases and aliases with custom Thai spellings.
        - Collapses repetitive letter-elongated variants (e.g., 3+ consecutive identical chars
          mapping to the same Thai name) to at most 2 examples + count to prevent prompt bloat.
        """
        if not isinstance(raw_aliases, list) or not raw_aliases:
            return ""

        distinct_parts = []
        elongated_samples = []
        seen_lower = {canonical_name.lower()}

        for a_obj in raw_aliases:
            if isinstance(a_obj, dict) and a_obj.get("name"):
                a_name = str(a_obj["name"]).strip()
                a_type = str(a_obj.get("type", "") or "").strip()
                a_th = str(a_obj.get("th") or th_name).strip()
            elif isinstance(a_obj, str) and a_obj.strip():
                a_name = a_obj.strip()
                a_type = ""
                a_th = th_name
            else:
                continue

            if not a_name or a_name.lower() in seen_lower:
                continue
            seen_lower.add(a_name.lower())

            is_elongated = bool(re.search(r"(.)\1{2,}", a_name)) and (a_th == th_name)
            if is_elongated:
                elongated_samples.append(a_name)
                continue

            if a_th != th_name:
                distinct_parts.append(f"`{a_name}`->**{a_th}**")
            elif a_type and a_type.lower() not in ("alias", "typo", "variant"):
                distinct_parts.append(f"`{a_name}`({a_type})")
            else:
                distinct_parts.append(f"`{a_name}`")

        if elongated_samples:
            if len(elongated_samples) <= 2:
                distinct_parts.extend(f"`{s}`" for s in elongated_samples)
            else:
                distinct_parts.append(f"`{elongated_samples[0]}`,`{elongated_samples[1]}` (+{len(elongated_samples) - 2} elongated)")

        return ", ".join(distinct_parts)

    @staticmethod
    def _format_ending_particle_rule(ep: str, formality_level: int, gender_str: str, is_self: bool = False) -> str:
        """กฎคำลงท้ายแบบ 'ระดับ' (สุภาพ/ไม่สุภาพ) — ไม่ล็อกคำลงท้ายเชิงอารมณ์ ดู taxonomy.json['ending_registers']"""
        return format_ending_register(ep, gender_str or "", formality_level, is_self=is_self)

    def format_glossary_for_prompt(self, matched: Dict[str, Dict[str, Any]]) -> str:
        """
        แปลงคำศัพท์และ Character Profiles ที่ Match ได้เป็น Compact Markdown Block (100% Lossless)
        สำหรับส่งเข้า Prompt ให้ LLM:
        1. Character Names (1:1 Lock + Engine Variable Tags + Aliases)
        2. Places & Locations (ถ้ามี)
        3. Items & Objects (ถ้ามี)
        4. Character Speech Profiles & Pairwise Pronouns (STRICT PRONOUNS & TONE)
        5. Custom Dictionary & Adult Lexicon (ถ้ามี)
        6. Contextual SFX, Onomatopoeia & Stage-Action Cues (ถ้ามี)
        (ไม่ใส่หมวด System / Skills ตามข้อกำหนด)
        """
        sections = []

        chars = matched.get("Characters", {})
        places = matched.get("Places", {})
        items = matched.get("Items", {})

        # 1. Character Names (MANDATORY 1:1 LOCK - Compact Lossless Format)
        if chars:
            name_lines = [
                "- **Character Names (1:1 LOCK; keep exact spelling, keep `<actor id=\"n\"/>` tags intact & apply that character's profile):**"
            ]
            for name, cinfo in chars.items():
                th_name = cinfo.get("th", name)
                actor_ids = self.name_to_actor_ids.get(name.lower(), [])
                extra_notes = []
                if actor_ids:
                    tags_display = ",".join(f'`<actor id="{aid}"/>`' for aid in actor_ids)
                    extra_notes.append(f"var:{tags_display}")

                raw_aliases = self.characters.get(name, {}).get("aliases", [])
                alias_str = self._format_compact_aliases(raw_aliases, name, th_name)
                if alias_str:
                    extra_notes.append(f"aka:{alias_str}")

                note_suffix = (" | " + " | ".join(extra_notes)) if extra_notes else ""
                if th_name == name:
                    name_lines.append(f"  * `{name}`->**{th_name}** (keep EN){note_suffix}")
                else:
                    name_lines.append(f"  * `{name}`->**{th_name}**{note_suffix}")
            sections.append("\n".join(name_lines))

        # 2. Places & Locations (Hard-Locked 1:1)
        if places:
            place_items = [f"`{name}`->**{pinfo.get('th', '')}**" for name, pinfo in places.items()]
            sections.append("- **Places (1:1 LOCK):** " + " | ".join(place_items))

        # 3. Items (Hard-Locked 1:1)
        if items:
            item_entries = [f"`{name}`->**{iinfo.get('th', '')}**" for name, iinfo in items.items()]
            sections.append("- **Items (1:1 LOCK):** " + " | ".join(item_entries))

        # 4. Character Speech Profiles & Relationship Dynamics (STRICT PRONOUNS & TONE - Compact 1-2 lines/char)
        profile_lines = []
        for name, cinfo in chars.items():
            has_profile = bool(
                cinfo.get("personality") or
                cinfo.get("self_pronoun") or
                cinfo.get("pair_rules") or
                cinfo.get("pronoun_summary") or
                (cinfo.get("gender") and cinfo.get("role"))
            )
            if not has_profile:
                continue

            th_name = cinfo.get("th", name)
            name_hdr = f"`{name}`" if th_name == name else f"`{name}`({th_name})"

            meta_parts = []
            if cinfo.get("gender"):
                meta_parts.append(str(cinfo["gender"]))
            if cinfo.get("role"):
                meta_parts.append(str(cinfo["role"]))
            meta_str = f" [{' | '.join(meta_parts)}]" if meta_parts else ""

            pro_parts = []
            if cinfo.get("self_pronoun"):
                pro_parts.append(f"ตัว=**{format_pronoun_options(cinfo['self_pronoun'], cinfo.get('self_options'))}**")
            if cinfo.get("target_pronoun"):
                pro_parts.append(f"เรียก=**{cinfo['target_pronoun']}**")
            if cinfo.get("third_person_pronoun"):
                pro_parts.append(f"บุรุษ3=**{cinfo['third_person_pronoun']}**")
            elif cinfo.get("pronoun_summary") and not pro_parts:
                pro_parts.append(f"สรรพนาม={cinfo['pronoun_summary']}")
            base_f = int(cinfo.get("formality_level", 2) or 2)
            pro_parts.append(self._format_ending_particle_rule(
                cinfo.get("ending_particle", ""), base_f, cinfo.get("gender", ""), is_self=False
            ))

            line_segments = [f"  * {name_hdr}{meta_str}"]
            if pro_parts:
                line_segments.append("base: " + ", ".join(pro_parts))
            if cinfo.get("personality"):
                line_segments.append(f"โทน: {cinfo['personality']}")
            profile_lines.append(" | ".join(line_segments))

            if cinfo.get("pair_rules"):
                pair_chunks = []
                for rule in cinfo["pair_rules"]:
                    tgt = rule["target"]
                    r_parts = []
                    # คำหลักของคู่เท่านั้น: คำของแต่ละบรรทัดถูกเลือกไว้แล้วใน pronoun_rule
                    self_set = format_pronoun_options(rule.get("self_pronoun"))
                    target_set = format_pronoun_options(rule.get("target_pronoun"))
                    if self_set:
                        r_parts.append(f"ตัว=**{self_set}**")
                    if target_set and tgt != "Self":
                        r_parts.append(f"เรียก=**{target_set}**")
                    if rule.get("address_terms") and tgt != "Self":
                        r_parts.append(f"เรียกขานต้นฉบับ={'/'.join(rule['address_terms'])}")
                    r_f = int(rule.get("formality_level", base_f) or base_f)
                    r_parts.append(self._format_ending_particle_rule(
                        rule.get("ending_particle", ""), r_f, cinfo.get("gender", ""), is_self=(tgt == "Self")
                    ))
                    if r_parts:
                        pair_chunks.append(f"`{tgt}`({', '.join(r_parts)})")
                if pair_chunks:
                    profile_lines.append("    - คู่สนทนา: " + "; ".join(pair_chunks))

        if profile_lines:
            header_profiles = "- **Profiles & Pairwise Pronouns (pronoun set per pair: first = default; omit pronouns where natural Thai omits them):**\n"
            sections.append(header_profiles + "\n".join(profile_lines))

        # 5. Custom Dictionary & Adult Lexicon (MANDATORY 1:1 LOCK - ZERO EVASION / ZERO DODGING)
        dict_terms = matched.get("Dictionary", {})
        if dict_terms:
            dict_lines = [
                "- **Custom Dictionary & Adult Lexicon (1:1 LOCK; use exact raw Thai terms in adult scenes, ZERO softening/evasion):**"
            ]
            for term, dinfo in dict_terms.items():
                th_val = dinfo.get("th", "")
                cat = dinfo.get("category", "")
                contexts = dinfo.get("contexts", {})
                prohibited = dinfo.get("prohibited", [])

                cat_suffix = f" ({cat})" if cat else ""
                segs = [f"  * `{term}`->**{th_val}**{cat_suffix}"]
                if contexts:
                    ctx_str = "; ".join(f"[{k}]='{v}'" for k, v in list(contexts.items())[:3])
                    segs.append(f"ctx: {ctx_str}")
                if prohibited:
                    segs.append(f"NO: {', '.join(prohibited)}")
                dict_lines.append(" | ".join(segs))
            sections.append("\n".join(dict_lines))

        # 6. Contextual SFX, Onomatopoeia & Stage-Action Cues (STRICT 1:1 *...* WRAPPER SYMMETRY)
        sfx_terms = matched.get("SFX", {})
        if sfx_terms:
            sfx_lines = [
                "- **SFX & Stage Actions (STRICT 1:1 `*...*` wrapper: keep `*...*` iff source has `*...*`; Stage Action=concise Thai action, Onomatopoeia=Thai sound):**"
            ]
            for term, sinfo in sfx_terms.items():
                contexts = sinfo.get("contexts", {})
                prohibited = sinfo.get("prohibited", [])
                kind_tag = "Stage Action" if str(sinfo.get("kind", "")).lower() == "stage_action" else "Onomatopoeia"
                segs = [f"  * `{term}` [{kind_tag}|{sinfo.get('type', 'SFX')}]"]
                if contexts:
                    ctx_str = "; ".join(f"[{k}]='{v}'" for k, v in list(contexts.items())[:3])
                    segs.append(ctx_str)
                if prohibited:
                    segs.append(f"NO: {', '.join(prohibited)}")
                sfx_lines.append(" | ".join(segs))
            sections.append("\n".join(sfx_lines))

        if not sections:
            return ""

        header = "### RELEVANT GLOSSARY & CHARACTER GUIDANCE (MANDATORY 1:1 LOCK):\n"
        return header + "\n\n".join(sections)

    def translate_speaker(self, speaker: str) -> str:
        """
        แปลงชื่อ Speaker เป็นภาษาไทยตาม Glossary:
        - Dan -> Dan
        - Mayor -> นายกเทศมนตรี
        - Masaru -> Masaru
        """
        if not speaker:
            return ""

        spk_clean = speaker.strip()

        # 1. ค้นหาใน Characters ตรงๆ
        if spk_clean in self.characters:
            th = self.characters[spk_clean].get("th")
            if th:
                return th

        # 2. ค้นหาแบบ Case-insensitive หรือ Aliases
        for name, cinfo in self.characters.items():
            if not isinstance(cinfo, dict):
                continue
            if name.lower() == spk_clean.lower():
                return cinfo.get("th", name)
            aliases = cinfo.get("aliases", [])
            if isinstance(aliases, list):
                for alias_obj in aliases:
                    if isinstance(alias_obj, dict):
                        alias_name = alias_obj.get("name", "")
                        alias_th = alias_obj.get("th", cinfo.get("th", name))
                    elif isinstance(alias_obj, str):
                        alias_name = alias_obj
                        alias_th = cinfo.get("th", name)
                    else:
                        continue
                    if alias_name.lower() == spk_clean.lower():
                        return alias_th

        # 3. ค้นหาใน Places (กรณี Speaker เป็นชื่อสถานที่/ร้าน)
        if spk_clean in self.places:
            return self.places[spk_clean].get("th", spk_clean)

        # 4. ค้นหาใน System_UI
        if spk_clean in self.system_ui:
            return self.system_ui[spk_clean].get("th", spk_clean)

        return spk_clean

    def _translate_action_suffix(self, action_suffix: str) -> str:
        """แปลส่วน Action/State Suffix ในกล่องชื่อจาก tlas_glossary.json['Speaker_Actions'] หรือ System_UI (Zero Hardcode)"""
        if not action_suffix:
            return ""
        act_clean = action_suffix.strip()
        for table in (self.speaker_actions, self.system_ui):
            if not isinstance(table, dict):
                continue
            if act_clean in table:
                th = table[act_clean].get("th", "").strip() if isinstance(table[act_clean], dict) else str(table[act_clean]).strip()
                if th:
                    return th
            act_low = act_clean.lower()
            for k, v in table.items():
                if k.lower() == act_low:
                    th = v.get("th", "").strip() if isinstance(v, dict) else str(v).strip()
                    if th:
                        return th
        # หากยังไม่มีคำแปลใน Glossary ให้คงต้นฉบับไว้ 100% ห้ามตัดทิ้ง
        return act_clean

    def _translate_tag_inner(self, inner: str) -> str:
        """
        แปลเนื้อหาภายใน Speaker Tag โดยแยกส่วน [ชื่อตัวละคร / \\N[id]] และ [Action Suffix]:
        - คงตัวแปรเอนจิน \\N[id] ไว้ 100% ห้ามแทนที่ด้วยชื่อตายตัว
        - แปลชื่อตัวละครจาก Characters ใน tlas_glossary.json (คงโค้ดสี \\C[n] ไว้)
        - แปล Action Suffix จาก Speaker_Actions ใน tlas_glossary.json (หากยังไม่มีคำแปลให้คงไว้ห้ามตัดทิ้ง)
        """
        raw_spk_part, canonical_spk, action_suffix = split_speaker_and_action(
            inner,
            actor_id_map=self.actor_id_map,
            known_characters=self.characters.keys(),
        )

        # 1. จัดการส่วนชื่อผู้พูด
        translated_spk_part = raw_spk_part
        if raw_spk_part and not re.search(r"\\[Nn]\[\d+\]", raw_spk_part) and canonical_spk:
            spk_th = self.translate_speaker(canonical_spk)
            if spk_th and spk_th != canonical_spk:
                if canonical_spk in raw_spk_part:
                    translated_spk_part = raw_spk_part.replace(canonical_spk, spk_th, 1)
                else:
                    translated_spk_part = spk_th

        # 2. จัดการส่วน Action/State Suffix (เช่น Thinking..., Writting..., Reading..., plays an audio...)
        if action_suffix:
            translated_action = self._translate_action_suffix(action_suffix)
            if translated_spk_part:
                return f"{translated_spk_part} {translated_action}"
            return translated_action

        return translated_spk_part or inner

    def translate_speaker_tag(self, prefix: str, allowed_styles: Optional[Set[str]] = None) -> str:
        """
        แปลงทั้งแท็ก Speaker ตามรูปแบบหลักที่ระบบตรวจจับได้ของเกมนั้นๆ (Auto-Detected Style Aware):
        - rpgm_namebox : '\\N<Name>', '\\Nr<\\N[1] Thinking...>', '\\Nc<Name>'
        - lenticular   : '【Name】', '【Name】\\n'
        - angle_colon  : '\\n<Name:>', '\\n<\\C[0]Name:\\C>'
        - angle_plain  : '<Name>'
        - square       : '[Name]'
        """
        if not prefix:
            return ""

        styles = allowed_styles if allowed_styles is not None else (self.detected_speaker_styles or ALL_SPEAKER_STYLES)

        # 1. RPG Maker NameBox: \N<...>, \Nr<...>, \Nc<...>, \Nl<...>, \n<...>
        if "rpgm_namebox" in styles:
            m_nb = re.match(r"^(\s*)(\\[Nn][a-zA-Z]{0,2})<([^>\r\n]+)>([\s\:\n]*)", prefix)
            if m_nb:
                lead, cmd, inner, trailing = m_nb.group(1), m_nb.group(2), m_nb.group(3), m_nb.group(4)
                new_inner = self._translate_tag_inner(inner)
                return f"{lead}{cmd}<{new_inner}>{trailing}{prefix[m_nb.end():]}"

        # 2. Lenticular Brackets: 【...】
        if "lenticular" in styles:
            m_len = re.match(r"^(\s*\\n|\s*\n)?【([^】]+)】([\s\:\n]*)", prefix)
            if m_len:
                lead = m_len.group(1) or ""
                inner = m_len.group(2)
                trailing = m_len.group(3) or ""
                new_inner = self._translate_tag_inner(inner)
                return f"{lead}【{new_inner}】{trailing}{prefix[m_len.end():]}"

        # 3. Angle Brackets with Colon: <Name:>
        if "angle_colon" in styles:
            m_ac = re.match(r"^(\s*\\n|\s*\n)?<([^>\r\n]+):>([\s\:\n]*)", prefix)
            if m_ac:
                lead = m_ac.group(1) or ""
                inner = m_ac.group(2)
                trailing = m_ac.group(3) or ""
                new_inner = self._translate_tag_inner(inner)
                return f"{lead}<{new_inner}:>{trailing}{prefix[m_ac.end():]}"

        # 4. Plain Angle Brackets: <Name>
        if "angle_plain" in styles:
            m_ang = re.match(r"^(\s*\\n|\s*\n)?<([^>]+)>([\s\:\n]*)", prefix)
            if m_ang:
                lead = m_ang.group(1) or ""
                inner = m_ang.group(2)
                trailing = m_ang.group(3) or ""
                new_inner = self._translate_tag_inner(inner)
                return f"{lead}<{new_inner}>{trailing}{prefix[m_ang.end():]}"

        # 5. Square Brackets: [...] (เมื่อไม่ใช่ RPG Maker control tags เช่น \\C[0], \\V[1])
        if "square" in styles:
            m_sq = re.match(r"^(\s*\\n|\s*\n)?\[([^\]]+)\]([\s\:\n]*)", prefix)
            if m_sq and not re.match(r"^\\[A-Za-z]+", prefix):
                lead = m_sq.group(1) or ""
                inner = m_sq.group(2)
                trailing = m_sq.group(3) or ""
                new_inner = self._translate_tag_inner(inner)
                return f"{lead}[{new_inner}]{trailing}{prefix[m_sq.end():]}"

        return prefix


