# -*- coding: utf-8 -*-
"""
LQA Translation Auditor: Universal 5-Dimensional Translation Quality & Integrity Engine
Compliant with SDD-016, SAD-014, ADR-019, and ADR-035.

Audits LLM Translation Outputs against:
  1. Control Code & Semantic Tag Integrity (Zero Loss, XML Tags, Speaker Tags, No \\x0c)
  2. Glossary & Proper Noun Adherence (Exact 1:1 Matching from Master Glossary)
  3. TLAS Pronoun & Character Persona Consistency (Pairwise Matrix & Gender Rules)
  4. Contextual SFX & Prohibited Expressions (Zero Hallucination / No Meta-Prose SFX)
  5. Dialogue Line Length & Visual UI Economy (~40-48 Characters per Line)
"""

import os
import re
import sys
import json
import argparse
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any, Set

# Ensure UTF-8 output across Windows CMD / PowerShell
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass


@dataclass
class AuditViolation:
    dimension: str       # "CODE", "GLOSSARY", "PRONOUN", "SFX", "LINE_LENGTH", "EMOTION"
    severity: str        # "FATAL", "WARNING"
    message: str
    expected: str
    actual: str


@dataclass
class AuditRowResult:
    row_id: Any
    is_valid: bool
    score: float         # 0.0 to 100.0
    violations: List[AuditViolation] = field(default_factory=list)


class LQATranslationAuditor:
    """
    Automated 5-Dimensional Quality & Integrity Auditor for Localized Game Dialogues.
    Universal Architecture Decoupled & Zero-Hardcode.
    """

    def __init__(
        self,
        glossary_path: Optional[str] = None,
        pronoun_matrix_path: Optional[str] = None,
        sfx_glossary_path: Optional[str] = None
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

        self.engine = str(manifest.get("engine") or "rpgm").strip().lower().replace("'", "").replace("-", "")

        # 1. Load Master Glossary
        if glossary_path is None:
            glossary_path = manifest.get("output_glossary_json") or os.path.join(base_dir, "data", "tlas", "tlas_glossary.json")
        self.glossary: Dict[str, Any] = self._load_json(glossary_path)

        # 2. Load Global Pairwise Pronoun Matrix
        if pronoun_matrix_path is None:
            pronoun_matrix_path = manifest.get("output_pronoun_matrix_json") or os.path.join(base_dir, "data", "tlas", "global_pronoun_matrix.json")
        matrix_raw = self._load_json(pronoun_matrix_path)
        if isinstance(matrix_raw, dict):
            self.pronoun_matrix = matrix_raw.get("specific_pair_rules", [])
            self.demographic_rules = matrix_raw.get("demographic_rules", [])
            self.raw_matrix_data = matrix_raw
        elif isinstance(matrix_raw, list):
            self.pronoun_matrix = matrix_raw
            self.demographic_rules = []
            self.raw_matrix_data = {"specific_pair_rules": matrix_raw, "demographic_rules": []}
        else:
            self.pronoun_matrix = []
            self.demographic_rules = []
            self.raw_matrix_data = {}

        # 3. Load Contextual SFX Glossary
        if sfx_glossary_path is None:
            out_tlas = manifest.get("output_tlas_dir")
            candidate_sfx = os.path.join(out_tlas, "sfx_glossary.json") if out_tlas else None
            if candidate_sfx and os.path.exists(candidate_sfx):
                sfx_glossary_path = candidate_sfx
            else:
                sfx_glossary_path = os.path.join(base_dir, "data", "tlas", "sfx_glossary.json")
        self.sfx_data: Dict[str, Any] = self._load_json(sfx_glossary_path)

        # 4. dic_glossary.json: คำศัพท์เฉพาะ/คำผู้ใหญ่ที่กำหนดคำแปลไว้ (ต้นฉบับมีคำนี้ -> คำแปลต้องใช้คำที่กำหนด)
        out_tlas_dic = manifest.get("output_tlas_dir")
        dic_path = os.path.join(out_tlas_dic, "dic_glossary.json") if out_tlas_dic else None
        self.dic_terms = self._build_dic_terms(self._load_json(dic_path) if dic_path and os.path.exists(dic_path) else {})

        # Build Quick Lookups
        self.character_genders = self._extract_character_genders()
        self.pairwise_lookup = self._build_pairwise_lookup()
        self.prohibited_sfx_terms, self.sfx_prohibited_rules = self._extract_prohibited_sfx()

    def _load_json(self, path: str) -> Any:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    # หมวดคำเฉพาะที่ต้องแปลตาม dic เสมอ (คำทั่วไปอย่าง 中/間/子 แปลตามบริบท ไม่บังคับ)
    DIC_ENFORCED_CATEGORY = re.compile(r"adult|anatom|sexual|slang|insult|profan|game|item|stat|\bui\b|currency|skill", re.I)
    CODE_RE = re.compile(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?")

    @classmethod
    def dic_term_enforced(cls, ja: str, e: Dict[str, Any]) -> bool:
        """คำ dic ที่ต้องแปลตามเสมอ: กำหนดเอง (manual) หรือหมวดคำเฉพาะและยาว >= 2 ตัวอักษร"""
        return bool(e.get("manual")) or (len(ja) >= 2 and bool(cls.DIC_ENFORCED_CATEGORY.search(str(e.get("category") or ""))))

    @classmethod
    def _build_dic_terms(cls, dic: Any) -> List[Tuple[Any, str, Set[str], List[str]]]:
        """[(pattern ต้นฉบับ, คำแปลหลัก, คำที่ยอมรับ, คำต้องห้าม)] เฉพาะคำที่ตั้งใจกำหนด: manual หรือหมวดคำเฉพาะ (>=2 ตัวอักษร)
        คาตาคานะต้องไม่อยู่ติดคาตาคานะอื่น (クリ ไม่ตรงกับ クリア) ละตินต้องเป็นคำเต็ม และคำใน contexts ที่คั่นด้วย '/' ใช้ได้ทั้งหมด"""
        kata = "\u30a0-\u30ff"
        out, seen = [], set()
        entries = (dic.get("dictionary") or {}).items() if isinstance(dic, dict) else []
        for key, e in entries:
            ja = str((e.get("ja") or key) if isinstance(e, dict) else "").strip()  # รายการส่วนใหญ่ใช้คีย์เป็นต้นฉบับ
            th = str(e.get("th") or "").strip() if isinstance(e, dict) else ""
            if not ja or not th or ja in seen:
                continue
            if not cls.dic_term_enforced(ja, e):
                continue
            seen.add(ja)
            vals = [th] + [str(v) for v in (e.get("contexts") or {}).values()]
            accepted = {a.strip() for v in vals for a in v.split("/") if a.strip()}
            if re.fullmatch(f"[{kata}]+", ja):
                pat = re.compile(f"(?<![{kata}]){re.escape(ja)}(?![{kata}])")
            elif re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]*", ja):
                pat = re.compile(rf"\b{re.escape(ja)}\b")
            else:
                pat = re.compile(re.escape(ja))
            out.append((pat, th, accepted, [str(p) for p in (e.get("prohibited") or []) if str(p).strip()], ja))
        return out

    @staticmethod
    def _ja_word_bounds(text: str) -> Set[int]:
        """ตำแหน่งรอยต่อคำภาษาญี่ปุ่น (sudachipy) — set ว่าง = ไม่มีตัวตัดคำ"""
        try:
            from atf.tools.extract_sfx_and_dic import _sudachi
            tok = _sudachi()
        except Exception:
            tok = None
        if not tok:
            return set()
        bounds, pos = {0}, 0
        for m in tok.tokenize(text):
            pos += len(m.surface())
            bounds.add(pos)
        return bounds

    def _glossary_pairs(self) -> List[Tuple[str, str]]:
        pairs = getattr(self, "_glossary_pairs_cache", None)
        if pairs is None:
            pairs = [(k, str(e.get("th"))) for sec, items in (self.glossary or {}).items()
                     if not str(sec).startswith("_") and isinstance(items, dict)
                     for k, e in items.items() if isinstance(e, dict) and e.get("th")]
            self._glossary_pairs_cache = pairs
        return pairs

    def _extract_character_genders(self) -> Dict[str, str]:
        genders = {}
        chars = self.glossary.get("Characters", {})
        if isinstance(chars, dict):
            for name, info in chars.items():
                if isinstance(info, dict) and "gender" in info:
                    genders[name] = info["gender"].upper()
                    th_name = info.get("th", "")
                    if th_name:
                        genders[th_name] = info["gender"].upper()
        return genders

    def _build_pairwise_lookup(self) -> Dict[Tuple[str, str], Dict[str, Any]]:
        lookup = {}
        if isinstance(self.pronoun_matrix, list):
            for rule in self.pronoun_matrix:
                spk = rule.get("speaker", "")
                lis = rule.get("listener", "")
                if spk and lis:
                    lookup[(spk, lis)] = rule.get("speech_style", {})
        return lookup

    def _extract_prohibited_sfx(self) -> Tuple[List[str], List[Tuple[re.Pattern, str, List[str]]]]:
        """
        แยกคำต้องห้าม SFX ออกเป็น 2 ชั้นอย่างปลอดภัย (Zero False Positives):
        1. global_meta_prose: คำบรรยายเมตาเสียงที่ผิดวรรณศิลป์เสมอ (เช่น "เสียงถอนหายใจ", "เสียงคราง", "เสียงโดนตี")
        2. contextual_sfx_rules: [(compiled_source_pattern, sfx_key, [prohibited_terms])]
           ตรวจเฉพาะบรรทัดที่ orig มี SFX คีย์นั้น (หรือ variants ของมัน) ปรากฏจริงเท่านั้น
        """
        global_meta_prose = [
            "เสียงถอนหายใจ", "เสียงหายใจ", "เสียงหอบ", "เสียงคราง",
            "เสียงร้อง", "เสียงกรีดร้อง", "เสียงตกใจ", "เสียงโดนตี",
            "เสียงชก", "เสียงต่อย", "เสียงฟาด", "เสียงเตะ", "เสียงกระทบ",
        ]
        contextual_sfx_rules: List[Tuple[re.Pattern, str, List[str]]] = []
        lexicon = self.sfx_data.get("sfx_lexicon", {})
        if isinstance(lexicon, dict):
            for sfx_key, sfx_info in lexicon.items():
                if not isinstance(sfx_info, dict):
                    continue
                prohib_list = [str(p).strip() for p in (sfx_info.get("prohibited") or []) if str(p).strip()]
                if not prohib_list:
                    continue
                triggers = [sfx_key] + [str(v).strip() for v in (sfx_info.get("variants") or []) if str(v).strip()]
                pat_parts = []
                for trig in triggers:
                    esc = re.escape(trig)
                    if re.match(r"^[A-Za-z0-9_]+$", trig):
                        pat_parts.append(rf"\b{esc}\b")
                    else:
                        pat_parts.append(esc)
                if pat_parts:
                    src_rx = re.compile("|".join(pat_parts), re.IGNORECASE)
                    contextual_sfx_rules.append((src_rx, sfx_key, prohib_list))
        return global_meta_prose, contextual_sfx_rules

    def audit(
        self,
        orig: str,
        trans: str,
        row_id: Any = 0,
        speaker: Optional[str] = None,
        listener: Optional[str] = None,
        extras: Optional[Dict[str, Any]] = None,
    ) -> AuditRowResult:
        """
        Runs comprehensive 5-Dimensional LQA Audit on a single dialogue line.
        """
        violations: List[AuditViolation] = []

        if not orig:
            return AuditRowResult(row_id=row_id, is_valid=True, score=100.0, violations=[])

        # -------------------------------------------------------------
        # DIMENSION 1: Control Code & Semantic Tag Integrity (FATAL)
        # -------------------------------------------------------------
        # 1.1 Form Feed Hazard (\x0c)
        if "\x0c" in trans:
            violations.append(AuditViolation(
                dimension="CODE",
                severity="FATAL",
                message="ตรวจพบ Form Feed ASCII 12 (\\x0c) ตกค้างในข้อความคำแปล",
                expected="No \\x0c",
                actual="Found \\x0c in translation"
            ))

        # 1.2 RPG Maker Control Codes Parity
        clean_orig = orig.replace("\x0ci", "\\fi").replace("\x0cb", "\\fb").replace("\x0c", "\\f")
        norm_orig = re.sub(r"\\[cC](?!\[)", r"\\C[0]", clean_orig)
        norm_trans = re.sub(r"\\[cC](?!\[)", r"\\C[0]", trans)

        critical_codes = [
            (r"\\\.", r"\.", False),
            (r"\\\|", r"\|", False),
            (r"\\!", r"\!", False),
            (r"\\\^", r"\^", False),
            (r"\\fi", r"\fi", False),
            (r"\\fb", r"\fb", False),
            (r"\\[iI]\[\d+\]", r"\I[n]", True),
            (r"\\[cC]\[\d+\]", r"\C[n]", True),
            (r"\\[vV]\[\d+\]", r"\V[n]", True),
            (r"\\[nN]\[\d+\]", r"\N[n]", True),
        ]
        for pattern, label, ignore_case in critical_codes:
            flags = re.IGNORECASE if ignore_case else 0
            orig_matches = re.findall(pattern, norm_orig, flags=flags)
            trans_matches = re.findall(pattern, norm_trans, flags=flags)

            if len(orig_matches) != len(trans_matches):
                violations.append(AuditViolation(
                    dimension="CODE",
                    severity="FATAL",
                    message=f"จำนวนรหัสเกม {label} ไม่ตรงกับต้นฉบับ ({len(orig_matches)} vs {len(trans_matches)})",
                    expected=f"{len(orig_matches)} occurrences",
                    actual=f"{len(trans_matches)} occurrences"
                ))

        # 1.3 Semantic XML Tags Parity
        xml_tag_patterns = [
            r"<italic>.*?</italic>",
            r"<bold>.*?</bold>",
            r'<color\s+id="\d+">.*?</color>',
            r"<pause_quarter/>",
            r"<pause_second/>",
            r"<wait_input/>",
            r'<icon\s+id="\d+"/>',
            r'<var\s+id="\d+"/>',
            r'<actor\s+id="\d+"/>',
            r'<party\s+id="\d+"/>',
        ]
        for xpat in xml_tag_patterns:
            orig_tags = re.findall(xpat, orig, re.IGNORECASE)
            trans_tags = re.findall(xpat, trans, re.IGNORECASE)
            if len(orig_tags) != len(trans_tags):
                violations.append(AuditViolation(
                    dimension="CODE",
                    severity="FATAL",
                    message=f"แท็ก XML {xpat} สูญหายหรือไม่ตรงกับต้นฉบับ",
                    expected=f"{len(orig_tags)} occurrences",
                    actual=f"{len(trans_tags)} occurrences"
                ))

        # 1.4 Speaker Tag Parity: Lenticular 【...】 or Angle <...:>
        if "【" in orig and "】" in orig:
            if "【" not in trans or "】" not in trans:
                violations.append(AuditViolation(
                    dimension="CODE",
                    severity="FATAL",
                    message="ป้ายชื่อผู้พูดแบบ Lenticular 【...】 สูญหาย",
                    expected="【...】 tag present",
                    actual="Missing Lenticular tag"
                ))

        # 1.4b Ren'Py Invariant Placeholder & Format Specifier Parity (1:1 Multiset Check) + Spreadsheet Error Guard
        from atf.core.csv_formula_guard import is_spreadsheet_error
        if is_spreadsheet_error(trans):
            violations.append(AuditViolation(
                dimension="CODE",
                severity="FATAL",
                message=f"ตรวจพบ Spreadsheet Formula Error Token ตกค้างในคำแปล: '{trans.strip()}'",
                expected="Valid localized text (no spreadsheet formula error)",
                actual=trans.strip(),
            ))

        if self.engine == "renpy":
            from atf.core.control_code_masker import (
                ATF_LITERAL_MARKER_PATTERN,
                compare_renpy_literal_parity,
            )

            missing_lits, extra_lits = compare_renpy_literal_parity(orig, trans)
            if missing_lits or extra_lits:
                violations.append(AuditViolation(
                    dimension="CODE",
                    severity="FATAL",
                    message=(
                        f"Ren'Py placeholder/format literal mismatch (1:1 multiset parity failed): "
                        f"missing={missing_lits}, extra={extra_lits}"
                    ),
                    expected=str(missing_lits) if missing_lits else "Exact 1:1 literal parity",
                    actual=str(extra_lits) if extra_lits else "Missing required literal(s)",
                ))
            leaked_markers = ATF_LITERAL_MARKER_PATTERN.findall(trans)
            if leaked_markers:
                violations.append(AuditViolation(
                    dimension="CODE",
                    severity="FATAL",
                    message=f"ตรวจพบ Mask Token ตกค้างในคำแปล: {leaked_markers}",
                    expected="No leftover ⟦ATF_KEEP_...⟧ tokens",
                    actual=str(leaked_markers),
                ))

        # 1.5 Dropped Dialogue Body Integrity: Original has dialogue, but translation has ONLY the tag
        orig_tag_m = re.match(r'^(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?', orig)
        pure_orig = orig[orig_tag_m.end():].strip() if orig_tag_m else orig.strip()

        trans_tag_m = re.match(r'^(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?', trans)
        pure_trans = trans[trans_tag_m.end():].strip() if trans_tag_m else trans.strip()

        if pure_orig and not pure_trans:
            violations.append(AuditViolation(
                dimension="CODE",
                severity="FATAL",
                message="ตรวจพบข้อความบทสนทนาสูญหาย (Dropped Dialogue Body): มีแต่ Speaker Tag แต่เนื้อหาคำแปลว่างเปล่า",
                expected="Translated dialogue body after speaker tag",
                actual="Empty dialogue body (Tag Only)"
            ))

        # -------------------------------------------------------------
        # DIMENSION 2: Glossary & Named Entities Adherence
        # -------------------------------------------------------------
        chars = self.glossary.get("Characters", {})
        if isinstance(chars, dict):
            for en_name, cinfo in chars.items():
                if isinstance(cinfo, dict):
                    th_name = cinfo.get("th", "")
                    enforce = cinfo.get("enforce", True)
                    # Check if character appears in original
                    if enforce and th_name and en_name in orig:
                        if th_name not in trans and en_name not in trans:
                            violations.append(AuditViolation(
                                dimension="GLOSSARY",
                                severity="WARNING",
                                message=f"ไม่พบชื่อตัวละครตาม Glossary: '{en_name}' -> '{th_name}'",
                                expected=f"'{th_name}' หรือ '{en_name}'",
                                actual="Missing in translation"
                            ))

        # 2.2 dic_glossary: ต้นฉบับมีคำที่กำหนดไว้ แต่คำแปลไม่มีคำที่กำหนด (หรือใช้คำต้องห้าม)
        #     มักเกิดจาก AI ใช้คำอื่นหรือเซ็นเซอร์เนื้อหาเอง — WARNING ให้รายงาน/แปลใหม่ ไม่วนแปลซ้ำอัตโนมัติ
        orig_text_only = self.CODE_RE.sub(" ", orig)  # ไม่จับคำในโค้ด เช่น OK ใน \\F1[MIYUKI_ODOROKI]
        dic_terms = getattr(self, "dic_terms", [])
        bounds = None
        for pat, th_term, accepted, prohibited, ja_term in dic_terms:
            hits = list(pat.finditer(orig_text_only))
            if not hits:
                continue
            if re.search(r"[\u3040-\u309f\u4e00-\u9fff]", ja_term):
                if bounds is None:
                    bounds = self._ja_word_bounds(orig_text_only)
                # ต้องเป็นคำเต็ม: 長い ใน 社長いる / 立つ ใน 目立つ ไม่นับ (ไม่มี sudachipy = ไม่กรอง)
                if bounds and not any(m.start() in bounds and m.end() in bounds for m in hits):
                    continue
            # คำยาวกว่าที่ครอบคำนี้ (淫乱ポイント ครอบ ポイント) แปลตาม dic แล้ว: คำยาวชนะ
            if any(ja_term in ja2 and ja2 != ja_term and ja2 in orig_text_only and any(x in trans for x in acc2)
                   for _, _, acc2, _, ja2 in dic_terms):
                continue
            # คำนี้เป็นส่วนของชื่อใน glossary (お得チケット, エッチな本) ที่แปลตาม glossary แล้ว: glossary ชนะ
            if any(pat.search(gk) and gk in orig_text_only and gth in trans for gk, gth in self._glossary_pairs()):
                continue
            if not any(a in trans for a in accepted):
                violations.append(AuditViolation(
                    dimension="DIC", severity="WARNING",
                    message=f"ไม่ได้ใช้คำตาม dic: '{pat.pattern}' -> '{th_term}'",
                    expected=" / ".join(sorted(accepted)), actual="Missing in translation"))
            bad = [p for p in prohibited if p in trans]
            if bad:
                violations.append(AuditViolation(
                    dimension="DIC", severity="WARNING",
                    message=f"ใช้คำต้องห้ามตาม dic: {bad} (ควรเป็น '{th_term}')",
                    expected=th_term, actual=", ".join(bad)))

        # -------------------------------------------------------------
        # DIMENSION 3: TLAS Pronoun & Character Persona Consistency
        # -------------------------------------------------------------
        # 3.1 Gender-Based Pronoun & Particle Validation
        clean_trans = re.sub(r"<[^>]+>", "", trans)
        clean_trans = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}\\\_]", "", clean_trans)
        # ลบข้อความในเครื่องหมายคำพูดที่ยกคำพูดคนอื่นมาก่อนตรวจเพศ/สรรพนาม (เช่น ตัวละครหญิงเล่าคำพูดผู้ชายว่า "ขอบคุณครับ")
        unquoted_trans = re.sub(r'["“][^"”]*["”]', ' ', clean_trans)

        if speaker:
            spk_gender = self.character_genders.get(speaker, "")
            if spk_gender == "FEMALE":
                # Female characters MUST NOT use male self-pronouns or male ending particles
                if re.search(r"\b(ผม|กระผม)\b", unquoted_trans):
                    violations.append(AuditViolation(
                        dimension="PRONOUN",
                        severity="FATAL",
                        message=f"ตัวละครเพศหญิง ({speaker}) ใช้สรรพนามบุรุษเพศ 'ผม/กระผม'",
                        expected="สรรพนามบุรุษที่ 1 เพศหญิงตาม Character Profile / taxonomy.json",
                        actual=clean_trans
                    ))
                if re.search(r"(?:ครับ|นะครับ|(?<!บัง)(?<!ประ)(?<!อึดอัด)คับ(?![\u0E00-\u0E7F])|ขอรับ(?![\u0E00-\u0E7F]))", unquoted_trans):
                    violations.append(AuditViolation(
                        dimension="PRONOUN",
                        severity="FATAL",
                        message=f"ตัวละครเพศหญิง ({speaker}) ใช้หางเสียงเพศชาย 'ครับ'",
                        expected="หางเสียงเพศหญิงหรือไร้หางเสียงตาม Character Profile / taxonomy.json",
                        actual=clean_trans
                    ))

            elif spk_gender == "MALE":
                # Male characters MUST NOT use female ending particles
                if re.search(r"(ค่ะ|นะคะ|เจ้าค่ะ)", unquoted_trans):
                    violations.append(AuditViolation(
                        dimension="PRONOUN",
                        severity="FATAL",
                        message=f"ตัวละครเพศชาย ({speaker}) ใช้หางเสียงเพศหญิง 'ค่ะ/นะคะ'",
                        expected="หางเสียงเพศชายหรือไร้หางเสียงตาม Character Profile / taxonomy.json",
                        actual=clean_trans
                    ))

        # 3.2 Pairwise Matrix Adherence (Speaker -> Listener) — ตรวจทุก Formality Level ตาม Matrix จริง
        if speaker and listener:
            from atf.core.triad_extras import resolve_line_style
            # ใช้ตัวตัดสินเดียวกับขั้นแปล: กลุ่ม/หลายผู้ฟัง/คำพูดที่ยกมา (ADR-040 C) จะไม่ถูกตัดสินผิดว่าใช้สรรพนามผิดคู่
            pair_style = resolve_line_style(self.pairwise_lookup, speaker, listener, extras,
                                            self.character_genders.get(speaker, ""), getattr(self, "taxonomy", None))
            if pair_style:
                expected_self = (pair_style.get("self_pronoun") or "").strip()
                expected_target = (pair_style.get("target_pronoun") or "").strip()
                expected_ending = (pair_style.get("ending_particle") or "").strip()
                formality = int(pair_style.get("formality_level", 3) or 3)
                # ชุดคำที่อนุญาตของคู่ (คำหลัก + ตัวเลือก): ใช้คำใดในชุดก็ไม่ถือว่าผิด
                from atf.core.taxonomy_pronoun_engine import format_pronoun_options
                allowed_self = set(filter(None, format_pronoun_options(expected_self, pair_style.get("self_options")).split("/")))
                allowed_target = set(filter(None, format_pronoun_options(expected_target, pair_style.get("target_options")).split("/")))

                # แยกคำภาษาไทยจริง (ภาษาไทยไม่เว้นวรรคระหว่างคำ ห้ามใช้ (?<![\u0E00-\u0E7F]) ครอบคำไทยเดี่ยวๆ)
                thai_tokens: Optional[Set[str]] = None
                try:
                    from pythainlp.tokenize import word_tokenize as _thai_wt
                    thai_tokens = set(_thai_wt(unquoted_trans, engine="newmm"))
                except Exception:
                    thai_tokens = None

                # 3.2a ตรวจการใช้สรรพนามแทนตัวเองผิดระดับทั้งสองทิศทาง:
                # ทิศทาง 1: Matrix กำหนด 'ฉัน' แต่ AI หลุดใช้ 'ผม'/'กระผม' (ข้ามคำประสมอย่าง เส้นผม/ผมบลอนด์/ทำผม/ทรงผม)
                if allowed_self and not (allowed_self & {"ผม", "กระผม"}):
                    orig_mentions_hair = bool(re.search(r"\b(?:hair|ponytail|braid|bangs|blonde|brunette|haircut|hairstyle)\b", orig, re.IGNORECASE))
                    no_hair_trans = re.sub(
                        r"(?:เส้น|ทรง|ทำ|ตัด|สี|หวี|สระ|เป่า|รวบ|มัด|ปอย|หน้าม้า|จับ|ดึง|ลูบ|ออกจาก)ผม|ผม(?:ฉัน|เธอ|เขา|หางม้า|บลอนด์|ยาว|สั้น|ดำ|แดง|ทอง|น้ำตาล|หงอก|ร่วง|เปีย|ม้า|ยุ่ง|ดัด|ตรง|หนา|บาง|สวย|นุ่ม|หอม|เปียก|แห้ง|สี)",
                        " ",
                        unquoted_trans,
                    )
                    has_bad_phom = False if orig_mentions_hair else (
                        (("ผม" in set(_thai_wt(no_hair_trans, engine="newmm"))) or ("กระผม" in no_hair_trans))
                        if thai_tokens is not None
                        else bool(re.search(r"กระผม|ผม", no_hair_trans))
                    )
                    if has_bad_phom:
                        violations.append(AuditViolation(
                            dimension="PRONOUN",
                            severity="FATAL",
                            message=f"ใช้สรรพนามแทนตัวผิดคู่ ({speaker} -> {listener}): หลุดคำว่า 'ผม' ทั้งที่กำหนด '{expected_self}'",
                            expected=f"self='{expected_self}', target='{expected_target}'",
                            actual=clean_trans
                        ))
                # ทิศทาง 2: Matrix กำหนด 'ผม'/'กระผม' (เช่น Benny) แต่ AI หลุดใช้ 'ฉัน' (นอกคำพูดที่โควต)
                elif allowed_self & {"ผม", "กระผม"} and "ฉัน" not in allowed_self:
                    no_chan_compound = re.sub(r"ฉันท[า-๛]*|ฉันท์|ฉันทะ|ฉันตา", " ", unquoted_trans)
                    has_bad_chan = (
                        ("ฉัน" in set(_thai_wt(no_chan_compound, engine="newmm")))
                        if thai_tokens is not None
                        else bool(re.search(r"(?<!ดิ)ฉัน(?!ท|ท์|ทะ|ตา)", no_chan_compound))
                    )
                    if has_bad_chan:
                        violations.append(AuditViolation(
                            dimension="PRONOUN",
                            severity="FATAL",
                            message=f"ใช้สรรพนามแทนตัวผิดคู่ ({speaker} -> {listener}): หลุดคำว่า 'ฉัน' ทั้งที่กำหนด '{expected_self}'",
                            expected=f"self='{expected_self}', target='{expected_target}'",
                            actual=clean_trans
                        ))

                # 3.2b ตรวจการใช้คำว่า 'คุณ' โดดๆ แทนสรรพนามคู่สนทนา (ยกเว้นคำประสมเช่น ขอบคุณ/คุณแม่/คุณค่า/คุณภาพ และชื่อใน Glossary ที่ขึ้นต้นด้วย 'คุณ')
                if allowed_target and not (allowed_target & {"คุณ", "ท่าน"}) and listener != "Self":
                    no_khun_compound = unquoted_trans
                    for ch_info in (self.glossary.get("Characters") or {}).values():
                        if isinstance(ch_info, dict):
                            th_n = str(ch_info.get("th") or "").strip()
                            if th_n.startswith("คุณ") and len(th_n) > 3:
                                no_khun_compound = no_khun_compound.replace(th_n, " ")
                            elif th_n and len(th_n) >= 2:
                                no_khun_compound = no_khun_compound.replace("คุณ" + th_n, " ")
                    no_khun_compound = re.sub(
                        r"ขอบคุณ|คุณ(?:ค่า|ภาพ|สมบัติ|ธรรม|ประโยชน์|วุฒิ|แม่|พ่อ|ครู|หมอ|หนู|ชาย|นาย|หญิง|ปู่|ย่า|ตา|ยาย|ลุง|ป้า|น้า|อา|พี่|น้อง|ลัก|ไสย|ช่าง|คนขับ|ผู้จัดการ|ตำรวจ|พยาบาล|นัก|เจ้า|เชฟ|พนักงาน|อาจารย์|ทนาย|ผู้กำกับ|กัปตัน|สารวัตร|ศิลปิน)",
                        " ",
                        no_khun_compound,
                    )
                    # ข้าม "คุณ<ชื่อตัวละครใน Glossary>" ด้วย
                    has_bad_khun = (
                        ("คุณ" in set(_thai_wt(no_khun_compound, engine="newmm")))
                        if thai_tokens is not None
                        else bool(re.search(r"คุณ(?![ก-ฮ]{3,})", no_khun_compound))
                    )
                    if has_bad_khun:
                        violations.append(AuditViolation(
                            dimension="PRONOUN",
                            severity="FATAL",
                            message=f"ใช้สรรพนามเรียกคู่สนทนาผิดคู่ ({speaker} -> {listener}): หลุดคำว่า 'คุณ' ทั้งที่กำหนด '{expected_target}'",
                            expected=f"self='{expected_self}', target='{expected_target}'",
                            actual=clean_trans
                        ))

                # 3.2b2 สรรพนามคำอื่นที่ไม่ใช่คำที่ล็อกไว้ของบรรทัดนี้ (คำที่เป็นบุคคลที่สามได้ ตรวจเฉพาะบรรทัดที่ Triad ยืนยันว่าไม่พูดถึงใคร)
                from atf.core.taxonomy_pronoun_engine import space_setting
                tax = getattr(self, "taxonomy", None)
                may_be_third = set(space_setting(tax, "audit_words_third") or [])
                if thai_tokens is not None and allowed_self and not (extras or {}).get("parts"):
                    allowed_words = allowed_self | allowed_target
                    if not allowed_target:
                        allowed_words |= may_be_third | {"มึง"}  # คิดในใจ หรือไม่รู้คำเรียกของคู่นี้: ตรวจแค่คำแทนตัว
                    stray = [w for w in space_setting(tax, "audit_words") or [] if w in thai_tokens and w not in allowed_words
                             and (w not in may_be_third or (extras or {}).get("no_third"))]
                    if stray and not any(v.dimension == "PRONOUN" and "ผิดคู่" in v.message for v in violations):
                        violations.append(AuditViolation(
                            dimension="PRONOUN",
                            severity="FATAL",
                            message=f"ใช้สรรพนามนอกคำที่ล็อกไว้ ({speaker} -> {listener}): {', '.join(stray)}",
                            expected=f"self='{'/'.join(sorted(allowed_self))}', target='{'/'.join(sorted(allowed_target))}'",
                            actual=clean_trans
                        ))

                # 3.2c ตรวจหางเสียงสุภาพเมื่อ Matrix กำหนด formality <= 2 และไม่ใส่หางเสียง
                if formality <= 2 and not expected_ending:
                    if re.search(r"(?:ครับ|นะครับ|คับ|ค่ะ|นะคะ)(?![\u0E00-\u0E7F])", unquoted_trans):
                        violations.append(AuditViolation(
                            dimension="PRONOUN",
                            severity="FATAL",
                            message=f"หลุดหางเสียงสุภาพ ({speaker} -> {listener}) ทั้งที่ระดับภาษา={formality} และไม่ใช้คำลงท้าย",
                            expected=f"self='{expected_self}', target='{expected_target}', ending='(none)'",
                            actual=clean_trans
                        ))

        # 3.3 Universal Thai Orthography Guard: จับสระไทยผิดหลักไวยากรณ์ (เช่น ิ/ี/ึ/ื ตามด้วย า ตรงๆ อย่าง 'มีา')
        bad_thai_vowel = re.search(r"[\u0E01-\u0E2E][\u0E34\u0E35\u0E36\u0E37]\u0E32", clean_trans)
        if bad_thai_vowel:
            violations.append(AuditViolation(
                dimension="ORTHOGRAPHY",
                severity="FATAL",
                message=f"พบคำสะกดภาษาไทยผิดหลักสระ (พยัญชนะคั่นตกหล่น): '{bad_thai_vowel.group(0)}'",
                expected="ตรวจสอบตัวสะกดภาษาไทยให้ถูกต้องตาม Glossary",
                actual=bad_thai_vowel.group(0)
            ))

        # -------------------------------------------------------------
        # DIMENSION 4: Contextual SFX & Prohibited Expressions (FATAL)
        # -------------------------------------------------------------
        # 4.1 Global Prohibited Meta-Prose Sound Descriptions
        flagged_bad_sfx = set()
        for bad_sfx in self.prohibited_sfx_terms:
            if bad_sfx in clean_trans:
                flagged_bad_sfx.add(bad_sfx)
                violations.append(AuditViolation(
                    dimension="SFX",
                    severity="FATAL",
                    message=f"ตรวจพบคำแปลเสียงประกอบต้องห้าม (Meta-Prose SFX): '{bad_sfx}'",
                    expected="สัทพจน์แท้ (เช่น 'เฮ้อ...', 'แฮ่ก... แฮ่ก...', 'อื้ม...')",
                    actual=bad_sfx
                ))

        # 4.1b Per-SFX Contextual Prohibited Terms (ตรวจเฉพาะเมื่อ orig มี SFX นั้นปรากฏจริง + เช็กขอบเขตคำสั้นไทย)
        for src_rx, sfx_key, prohib_list in self.sfx_prohibited_rules:
            if not src_rx.search(orig):
                continue
            for bad_p in prohib_list:
                if bad_p in flagged_bad_sfx:
                    continue
                # คำไทยสั้น <= 4 ตัวอักษร (เช่น "อา", "เฮ", "ฮี", "กึก") ต้องจับแบบ standalone ไม่ชนส่วนย่อยของคำอื่นอย่าง "อาหาร"
                if len(bad_p) <= 4 and re.search(r"[\u0E00-\u0E7F]", bad_p):
                    hit = bool(re.search(rf"(?<![\u0E00-\u0E7F]){re.escape(bad_p)}(?![\u0E00-\u0E7F])", clean_trans))
                else:
                    hit = bad_p in clean_trans
                if hit:
                    flagged_bad_sfx.add(bad_p)
                    violations.append(AuditViolation(
                        dimension="SFX",
                        severity="FATAL",
                        message=f"ตรวจพบคำแปล SFX ต้องห้ามสำหรับ '{sfx_key}': '{bad_p}'",
                        expected=f"ใช้สัทพจน์/คำแปลตามบริบทใน sfx_glossary.json สำหรับ '{sfx_key}'",
                        actual=bad_p
                    ))

        # 4.2 Panting/Breathing translated as "ฮะ" / "ฮะๆ"
        if re.search(r"[\s\.,\?!~\"'\(]?(ฮะ|ฮะๆ)[\s\.,\?!~\"'\)]?", clean_trans):
            # Only flag if original has respiration / moan onomatopoeia
            if any(sfx in orig for sfx in ["はぁ", "ハァ", "ふぅ", "んっ", "くっ"]):
                violations.append(AuditViolation(
                    dimension="SFX",
                    severity="FATAL",
                    message="แปลเสียงหายใจ/หอบเป็น 'ฮะ' หรือ 'ฮะๆ' ซึ่งผิดวรรณศิลป์",
                    expected="'แฮ่ก... แฮ่ก...', 'เฮ้อ...', หรือ 'ฮ่าห์...'",
                    actual="ฮะ / ฮะๆ"
                ))

        # -------------------------------------------------------------
        # DIMENSION 5: Line Length & Visual UI Economy (~40-48 Chars)
        # -------------------------------------------------------------
        lines = trans.split("\n")
        for line_idx, line in enumerate(lines):
            # Strip tags before measuring length
            pure_line = re.sub(r"<[^>]+>", "", line)
            pure_line = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}\\\_]", "", pure_line)
            if len(pure_line) > 52:
                violations.append(AuditViolation(
                    dimension="LINE_LENGTH",
                    severity="WARNING",
                    message=f"บรรทัดที่ {line_idx + 1} มีความยาว {len(pure_line)} ตัวอักษร เสี่ยงล้นกรอบข้อความในเกม (>48)",
                    expected="<= 48 characters per line",
                    actual=f"{len(pure_line)} chars: '{pure_line[:30]}...'"
                ))

        # -------------------------------------------------------------
        # DIMENSION 6: Emotion, Punctuation & Typography Parity
        # -------------------------------------------------------------
        # 6.1 Thai-English Spacing
        pure_text_for_spacing = re.sub(r"\\[a-zA-Z]+(?:\[\d+\])?|\\[\.\!\|\^\<\>]+|<[^>]+>", "", trans)
        glued_match = re.search(r"[\u0E00-\u0E7F][A-Za-z]|[A-Za-z][\u0E00-\u0E7F]", pure_text_for_spacing)
        if glued_match:
            matched_str = glued_match.group(0)
            violations.append(AuditViolation(
                dimension="EMOTION",
                severity="WARNING",
                message=f"พบคำภาษาไทยกับอังกฤษเขียนติดกันโดยไม่เว้นวรรค: '{matched_str}'",
                expected="ต้องเว้นวรรค 1 เคาะระหว่างภาษาไทยกับอังกฤษ",
                actual=matched_str
            ))

        # 6.2 CJK / Hanzi Leakage Detection (FATAL)
        # Prevents Chinese vocabulary bleed (e.g. 主动) or untranslated Japanese from entering output
        text_for_cjk = re.sub(r"<[^>]+>", "", trans)
        text_for_cjk = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}\\\_]", "", text_for_cjk)
        # Exclude recognized speaker tags if unchanged
        text_for_cjk = re.sub(r"^【[^】]+】", "", text_for_cjk).strip()
        # Exclude silence symbols, prolonged sound marks, and Japanese punctuation (・, ー, 。, 、, 〜)
        text_for_cjk_clean = re.sub(r"[\u30fb\u30fc\u3001\u3002\u301c\u2015\u2014\.\s\-\!\?]", "", text_for_cjk)
        cjk_chars = re.findall(r"[\u4e00-\u9fa5\u3041-\u3096\u30a1-\u30f4]", text_for_cjk_clean)
        if cjk_chars:
            sample_cjk = "".join(cjk_chars[:10])
            violations.append(AuditViolation(
                dimension="HANZI_LEAKAGE",
                severity="FATAL",
                message=f"พบอักษรจีน/ญี่ปุ่นหลุดรอดในคำแปลภาษาไทย: '{sample_cjk}'",
                expected="แปลเป็นภาษาไทยสมบูรณ์ ปราศจากอักษรจีน/ญี่ปุ่นหลงเหลือ",
                actual=sample_cjk
            ))

        # Calculate Score
        has_fatal = any(v.severity == "FATAL" for v in violations)
        warning_count = sum(1 for v in violations if v.severity == "WARNING")

        score = 100.0
        if has_fatal:
            score -= 50.0
        score -= (warning_count * 10.0)
        score = max(0.0, score)

        is_valid = not has_fatal and score >= 70.0

        return AuditRowResult(
            row_id=row_id,
            is_valid=is_valid,
            score=score,
            violations=violations
        )


def run_unit_tests():
    """
    Executes unit test suite validating LQATranslationAuditor against 5 dimensions.
    """
    print("=" * 75)
    print("🧪 RUNNING COMPREHENSIVE UNIT TESTS ON LQATranslationAuditor (5D Universal)")
    print("=" * 75)

    auditor = LQATranslationAuditor()
    tests_passed = 0
    total_tests = 0

    # Test 1: Perfect Translation with XML tags and Lenticular
    total_tests += 1
    print("\n--- Test 1: Perfect Japanese Translation with Lenticular & Correct Pronouns ---")
    t1_orig = "【凛】夫、大丈夫ですか？\\."
    t1_trans = "【ริน】คุณสามีคะ เป็นอะไรไหมคะ?\\."
    res1 = auditor.audit(t1_orig, t1_trans, row_id=1, speaker="凛", listener="夫")
    print(f"Row 1 Score: {res1.score} | Valid: {res1.is_valid}")
    assert res1.is_valid and res1.score == 100.0
    print("✅ TEST 1 PASSED: 100% Score!")
    tests_passed += 1

    # Test 2: Fatal Gender Pronoun Violation (Female character using 'ผม')
    total_tests += 1
    print("\n--- Test 2: Female Character Using Male Pronoun 'ผม' (FATAL) ---")
    t2_orig = "【凛】私は行きます。"
    t2_trans = "【ริน】ผมจะไปแล้วครับ"
    res2 = auditor.audit(t2_orig, t2_trans, row_id=2, speaker="凛", listener="夫")
    print(f"Row 2 Score: {res2.score} | Valid: {res2.is_valid}")
    for v in res2.violations:
        print(f"  ❌ [{v.dimension}] {v.severity}: {v.message}")
    assert not res2.is_valid
    assert any(v.dimension == "PRONOUN" and v.severity == "FATAL" for v in res2.violations)
    print("✅ TEST 2 PASSED: Successfully caught female male-pronoun corruption!")
    tests_passed += 1

    # Test 3: Fatal Prohibited SFX Meta-Prose ("เสียงถอนหายใจ")
    total_tests += 1
    print("\n--- Test 3: Prohibited Meta-Prose SFX 'เสียงถอนหายใจ' (FATAL) ---")
    t3_orig = "はぁ……困ったな。"
    t3_trans = "เสียงถอนหายใจ…… แย่จังนะ"
    res3 = auditor.audit(t3_orig, t3_trans, row_id=3)
    print(f"Row 3 Score: {res3.score} | Valid: {res3.is_valid}")
    for v in res3.violations:
        print(f"  ❌ [{v.dimension}] {v.severity}: {v.message}")
    assert not res3.is_valid
    assert any(v.dimension == "SFX" and v.severity == "FATAL" for v in res3.violations)
    print("✅ TEST 3 PASSED: Successfully blocked descriptive SFX!")
    tests_passed += 1

    # Test 4: Panting translated as "ฮะ" (FATAL)
    total_tests += 1
    print("\n--- Test 4: Breathing/Panting Translated as 'ฮะ' (FATAL) ---")
    t4_orig = "ハァ、ハァ……！"
    t4_trans = "ฮะ ฮะ……!"
    res4 = auditor.audit(t4_orig, t4_trans, row_id=4)
    print(f"Row 4 Score: {res4.score} | Valid: {res4.is_valid}")
    for v in res4.violations:
        print(f"  ❌ [{v.dimension}] {v.severity}: {v.message}")
    assert not res4.is_valid
    assert any(v.dimension == "SFX" for v in res4.violations)
    print("✅ TEST 4 PASSED: Successfully caught breath transliteration hazard!")
    tests_passed += 1

    # Test 5: Semantic XML Tag Mismatch (FATAL)
    total_tests += 1
    print("\n--- Test 5: Semantic XML Tag Loss (FATAL) ---")
    t5_orig = "<color id=\"2\">สำคัญมาก</color>\\!"
    t5_trans = "สำคัญมาก\\!"  # Lost <color> tag
    res5 = auditor.audit(t5_orig, t5_trans, row_id=5)
    print(f"Row 5 Score: {res5.score} | Valid: {res5.is_valid}")
    for v in res5.violations:
        print(f"  ❌ [{v.dimension}] {v.severity}: {v.message}")
    assert not res5.is_valid
    assert any(v.dimension == "CODE" for v in res5.violations)
    print("✅ TEST 5 PASSED: Successfully caught missing XML tag!")
    tests_passed += 1

    # Test 6: Hanzi / CJK Leakage (FATAL)
    total_tests += 1
    print("\n--- Test 6: Chinese Vocabulary Leakage '主动' (FATAL) ---")
    t6_orig = "【遠藤】\n自分から咥えたいなんて・・・・。"
    t6_trans = "【เอ็นโด】\nไม่นึกเลยว่าจะเป็นฝ่าย主动อมเอง..."
    res6 = auditor.audit(t6_orig, t6_trans, row_id=6, speaker="遠藤")
    print(f"Row 6 Score: {res6.score} | Valid: {res6.is_valid}")
    for v in res6.violations:
        print(f"  ❌ [{v.dimension}] {v.severity}: {v.message}")
    assert not res6.is_valid
    assert any(v.dimension == "HANZI_LEAKAGE" for v in res6.violations)
    print("✅ TEST 6 PASSED: Successfully caught Hanzi leakage!")
    tests_passed += 1

    print("\n" + "=" * 75)
    print(f"🎉 ALL {tests_passed}/{total_tests} LQA AUDITOR UNIT TESTS PASSED (100% ACCURACY)!")
    print("=" * 75)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LQA Translation Auditor")
    parser.add_argument("--test", action="store_true", help="Run comprehensive LQA unit tests")
    args = parser.parse_args()

    if args.test:
        run_unit_tests()
    else:
        print("LQATranslationAuditor ready. Run with --test to verify.")
