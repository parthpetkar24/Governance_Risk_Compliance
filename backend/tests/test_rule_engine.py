from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.engine.derivation import derive_soa_rows
from app.engine.justification import LLMJustificationProvider

SEED = json.loads((ROOT / "data" / "controls_seed.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))


def _all_controls():
    out = []
    for idx, c in enumerate(SEED["iso27001"]):
        out.append({"standard": "ISO27001", "control_id": c["id"], "title": c["title"], "theme": c["theme"], "statement": "", "sort_order": idx})
    for idx, c in enumerate(SEED["iso42001"]):
        out.append({"standard": "ISO42001", "control_id": c["id"], "title": c["title"], "theme": c["theme"], "statement": "", "sort_order": idx})
    return out


def test_c25_no_excludes_a825_to_a830():
    profile = {"name": "Acme", "sectors": ["MFG"], "ai_roles": ["none"]}
    responses = {
        "C25": {"status": "answered", "answer": "No", "note": "All software is commercial off-the-shelf", "evidence_ref": "IT Policy"},
    }
    rows = derive_soa_rows(controls=_all_controls(), questions=QUESTIONS, profile=profile, responses_by_id=responses)
    by_pk = {f"{r['standard']}:{r['control_id']}": r for r in rows}

    for num in range(25, 31):
        row = by_pk[f"ISO27001:A.8.{num}"]
        assert row["applicable"] is False
        assert row["implementation_status"] == "Not applicable"
        assert "C25" in row["justification"]

    # Non-dev control stays applicable
    assert by_pk["ISO27001:A.5.1"]["applicable"] is True


def test_third_party_ai_excludes_a6_dev_keeps_a9_a10():
    profile = {"name": "Acme", "sectors": ["SAAS"], "ai_roles": ["we deploy third-party AI in our operations"]}
    responses = {
        "AI01": {"status": "answered", "answer": ["we deploy third-party AI in our operations"], "note": "", "evidence_ref": ""},
        "AI14": {"status": "answered", "answer": "Yes", "note": "Acceptable use policy published", "evidence_ref": "AI-AUP.pdf"},
    }
    rows = derive_soa_rows(controls=_all_controls(), questions=QUESTIONS, profile=profile, responses_by_id=responses)
    by_pk = {f"{r['standard']}:{r['control_id']}": r for r in rows}

    assert by_pk["ISO42001:A.6.1.2"]["applicable"] is False
    assert by_pk["ISO42001:A.6.2.3"]["applicable"] is False
    assert by_pk["ISO42001:A.9.2"]["applicable"] is True
    assert by_pk["ISO42001:A.10.2"]["applicable"] is True


def test_conflicting_answers_lower_confidence_and_flag_review():
    profile = {"name": "Acme", "sectors": ["MFG"], "ai_roles": ["none"]}
    responses = {
        "C25": {"status": "answered", "answer": "No", "note": "", "evidence_ref": ""},
        "MFG06": {"status": "answered", "answer": "Yes", "note": "Ships connected firmware", "evidence_ref": ""},
    }
    rows = derive_soa_rows(controls=_all_controls(), questions=QUESTIONS, profile=profile, responses_by_id=responses)
    by_pk = {f"{r['standard']}:{r['control_id']}": r for r in rows}

    row = by_pk["ISO27001:A.8.25"]
    assert row["applicable"] is True
    assert row["confidence"] == "Low"
    assert row["review_flag"] is True


def test_edited_row_preserved_across_regeneration():
    profile = {"name": "Acme", "sectors": [], "ai_roles": ["none"]}
    existing = {
        "ISO27001:A.5.1": {
            "applicable": True,
            "justification": "Custom human-authored justification",
            "implementation_status": "Implemented",
            "control_owner": "VP Security",
            "is_edited": True,
            "edited_fields": ["justification", "control_owner"],
        }
    }
    rows = derive_soa_rows(
        controls=_all_controls(),
        questions=QUESTIONS,
        profile=profile,
        responses_by_id={},
        existing_rows=existing,
    )
    by_pk = {f"{r['standard']}:{r['control_id']}": r for r in rows}
    a51 = by_pk["ISO27001:A.5.1"]
    assert a51["is_edited"] is True
    assert a51["justification"] == "Custom human-authored justification"
    assert a51["control_owner"] == "VP Security"


def test_llm_citation_validator_rejects_uncited_output():
    provider = LLMJustificationProvider("openai", "dummy", "gpt-4o-mini")
    assert provider._validate_citations("Control is applicable per C25.", {"C25"}) is True
    assert provider._validate_citations("Control is applicable because the org said so.", {"C25"}) is False
