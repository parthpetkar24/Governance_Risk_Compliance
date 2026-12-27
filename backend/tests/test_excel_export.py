from __future__ import annotations

import io
import json
import sys
from datetime import date
from pathlib import Path

import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.engine.derivation import derive_soa_rows
from app.export.excel_exporter import build_soa_workbook, safe_org_filename
from app.regulatory.evaluator import evaluate_regulatory_overlay

SEED = json.loads((ROOT / "data" / "controls_seed.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((ROOT / "data" / "questions.json").read_text(encoding="utf-8"))


def _controls():
    out = []
    for idx, c in enumerate(SEED["iso27001"]):
        out.append({"standard": "ISO27001", "control_id": c["id"], "title": c["title"], "theme": c["theme"], "statement": "CONFIDENTIAL_STD_TEXT", "sort_order": idx})
    for idx, c in enumerate(SEED["iso42001"]):
        out.append({"standard": "ISO42001", "control_id": c["id"], "title": c["title"], "theme": c["theme"], "statement": "CONFIDENTIAL_STD_TEXT", "sort_order": idx})
    return out


def test_excel_workbook_structure_formulas_and_formatting():
    profile = {
        "name": "Acme Manufacturing",
        "sectors": ["MFG"],
        "size_band": "251-1000",
        "operating_countries": ["IN"],
        "data_subject_countries": ["IN"],
        "ai_roles": ["none"],
        "certification_target": "both",
        "scope_statement": "Plant 1 and corporate IT",
    }
    responses = {
        "C04": {"status": "answered", "answer": "Yes", "note": "Approved annually", "evidence_ref": "POL-01.pdf"},
        "C25": {"status": "answered", "answer": "No", "note": "", "evidence_ref": ""},
    }
    soa_rows = derive_soa_rows(
        controls=_controls(),
        questions=QUESTIONS,
        profile=profile,
        responses_by_id=responses,
    )
    reg = evaluate_regulatory_overlay(
        profile=profile,
        responses_by_id=responses,
        soa_rows=soa_rows,
        reference_date=date(2026, 12, 14),
    )

    xlsx_bytes = build_soa_workbook(
        profile=profile,
        standards_status={
            "ISO27001": {"parsed_count": 93, "is_working_labels": True, "filename": ""},
            "ISO42001": {"parsed_count": 38, "is_working_labels": True, "filename": ""},
        },
        soa_rows=soa_rows,
        questions=QUESTIONS,
        responses_by_id=responses,
        regulatory_overlay=reg,
        change_log=[],
        include_control_text=False,
        export_date=date(2026, 12, 14),
    )

    assert safe_org_filename("Acme Manufacturing", date(2026, 12, 14)) == "Annex_SoA_Acme_Manufacturing_2026-12-14.xlsx"

    wb = load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
    assert wb.sheetnames == [
        "Cover",
        "SoA ISO 27001",
        "SoA ISO 42001",
        "Responses",
        "Gaps and Actions",
        "Regulatory Map",
        "Change Log",
    ]

    ws_cover = wb["Cover"]
    # Verify live formula exists on Cover
    formulas = [
        ws_cover.cell(row=r, column=2).value
        for r in range(1, ws_cover.max_row + 1)
        if isinstance(ws_cover.cell(row=r, column=2).value, str) and ws_cover.cell(row=r, column=2).value.startswith("=")
    ]
    assert any("COUNTA('SoA ISO 27001'" in f for f in formulas)
    assert any("COUNTIF('SoA ISO 27001'" in f for f in formulas)

    ws_27 = wb["SoA ISO 27001"]
    ws_42 = wb["SoA ISO 42001"]
    assert ws_27.max_row == 94  # header + 93 controls
    assert ws_42.max_row == 39  # header + 38 controls
    assert ws_27.max_column == 14  # control text excluded by default
    assert ws_27["A1"].fill.start_color.rgb.endswith("0B0F14")
    assert ws_27.freeze_panes == "A2"
    assert len(ws_27.data_validations.dataValidation) == 2
    assert len(ws_27.conditional_formatting) == 3
    assert ws_27.page_setup.orientation == ws_27.ORIENTATION_LANDSCAPE
    assert ws_27.page_setup.fitToWidth == 1
    assert "CONFIDENTIAL_STD_TEXT" not in str([[c.value for c in row] for row in ws_27.iter_rows()])


def test_unjustified_exclusion_blocks_excel_export():
    rows = [
        {
            "standard": "ISO27001",
            "control_id": "A.8.25",
            "control_title": "Secure dev",
            "theme": "Technological",
            "applicable": False,
            "justification": "   ",
            "implementation_status": "Not applicable",
            "basis": [],
            "risk_driver": "Standard",
            "control_owner": "Eng",
            "evidence_expected": "",
            "regulatory_refs": [],
            "confidence": "High",
            "review_flag": True,
        }
    ]
    with pytest.raises(ValueError, match="excluded controls lack justification"):
        build_soa_workbook(
            profile={"name": "Test"},
            standards_status={},
            soa_rows=rows,
            questions=QUESTIONS,
            responses_by_id={},
            regulatory_overlay=[],
            change_log=[],
        )
