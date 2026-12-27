from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from app.parsers.iso_pdf_parser import parse_iso_pdf
from generate_sample_pdfs import build_pdf_bytes

SEED = json.loads((ROOT / "data" / "controls_seed.json").read_text(encoding="utf-8"))


def test_parse_synthetic_iso27001_pdf():
    pdf_bytes = build_pdf_bytes("Synthetic ISO 27001 Sample", SEED["iso27001"])
    res = parse_iso_pdf(pdf_bytes, "ISO27001")
    assert res.status == "parsed"
    assert res.parsed_count == 93
    assert res.expected_count == 93
    assert res.theme_counts == {
        "Organizational": 37,
        "People": 8,
        "Physical": 14,
        "Technological": 34,
    }
    assert res.warnings == []
    assert res.controls[0].control_id == "A.5.1"
    assert "Synthetic test statement" in res.controls[0].statement


def test_parse_synthetic_iso42001_pdf():
    pdf_bytes = build_pdf_bytes("Synthetic ISO 42001 Sample", SEED["iso42001"])
    res = parse_iso_pdf(pdf_bytes, "ISO42001")
    assert res.status == "parsed"
    assert res.parsed_count == 38
    assert res.expected_count == 38
    assert len(res.theme_counts) == 9
    assert res.warnings == []
    assert res.controls[0].control_id == "A.2.2"


def test_incomplete_pdf_triggers_warning():
    pdf_bytes = build_pdf_bytes("Incomplete 27001 Sample", SEED["iso27001"], limit=10)
    res = parse_iso_pdf(pdf_bytes, "ISO27001")
    assert res.status == "warning"
    assert res.parsed_count == 10
    assert len(res.warnings) > 0
