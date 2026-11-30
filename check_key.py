"""Verify your Gemini key: `GEMINI_API_KEY=xxx python check_key.py`"""
import os

from dotenv import load_dotenv

load_dotenv()
from src.gemini_advisor import MODEL, check_connection

ok, msg = check_connection(os.getenv("GEMINI_API_KEY"))
print(f"{'✅ OK' if ok else '❌ FAILED'} [{MODEL}] {msg}")
raise SystemExit(0 if ok else 1)
