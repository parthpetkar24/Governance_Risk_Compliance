from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
QUESTIONS_PATH = DATA_DIR / "questions.json"
SEED_PATH = DATA_DIR / "controls_seed.json"
JURISDICTIONS_DIR = DATA_DIR / "jurisdictions"
SAMPLE_STATE_PATH = DATA_DIR / "sample_state_manufacturing_ai.json"

DEFAULT_DB_PATH = DATA_DIR / "annex.db"


def get_db_path() -> Path:
    raw = os.getenv("ANNEX_DB_PATH", str(DEFAULT_DB_PATH))
    p = Path(raw)
    if not p.is_absolute():
        p = ROOT_DIR / p
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def get_llm_config() -> dict[str, str]:
    return {
        "provider": os.getenv("LLM_PROVIDER", "").strip(),
        "api_key": os.getenv("LLM_API_KEY", "").strip(),
        "model": os.getenv("LLM_MODEL", "").strip(),
    }
