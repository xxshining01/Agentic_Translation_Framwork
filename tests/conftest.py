import os
import sys

# atf.py ที่ราก repo บังแพ็กเกจ atf (pytest ใส่ราก repo ไว้หน้า sys.path ตอนเก็บ test): โหลดแพ็กเกจจริงจาก src ไว้ก่อน
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import atf.core  # noqa: E402,F401
