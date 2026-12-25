#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Manifest Path Resolver (Multi-Project Isolation)
===========================================================
คืนค่าพาธของไฟล์ Manifest ประจำโปรเจกต์:
  1. หากกำหนด Environment Variable `ATF_MANIFEST_PATH` (เช่นผ่าน `python atf.py --manifest ...`)
     จะใช้พาธนั้น (รองรับทั้ง Absolute และ Relative ต่อ Workspace Root)
  2. มิฉะนั้นจะใช้ค่าเริ่มต้น `data/project_manifest.json` ตามเดิม 100%
"""

import json
import os
from typing import Any, Dict, Optional

DEFAULT_WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))


def get_manifest_path(workspace_root: Optional[str] = None) -> str:
    root = os.path.abspath(workspace_root) if workspace_root else DEFAULT_WORKSPACE_ROOT
    env_p = (os.environ.get("ATF_MANIFEST_PATH") or "").strip().strip('"').strip("'")
    if env_p:
        return env_p if os.path.isabs(env_p) else os.path.abspath(os.path.join(root, env_p))
    return os.path.join(root, "data", "project_manifest.json")


def load_manifest(workspace_root: Optional[str] = None) -> Dict[str, Any]:
    """อ่าน Manifest ที่ใช้งานอยู่ (ตาม get_manifest_path) — ไม่มีไฟล์คืน {}.
    Manifest ที่อ่านไม่ได้ต้อง Error ทันที: ถ้าคืน {} เงียบๆ ทุก Stage จะหันไปเขียนลง data/tlas ค่าเริ่มต้นแทน output_dir จริง"""
    path = get_manifest_path(workspace_root)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)
