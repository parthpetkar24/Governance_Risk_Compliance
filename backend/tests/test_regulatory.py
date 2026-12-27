from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.regulatory.evaluator import evaluate_regulatory_overlay


def test_dpdp_phased_dates_relative_to_2026_12_14():
    profile = {
        "name": "Acme India",
        "sectors": ["FIN"],
        "operating_countries": ["IN"],
        "data_subject_countries": ["IN"],
        "ai_roles": ["none"],
    }
    responses = {
        "P06": {"status": "answered", "answer": "No", "note": "", "evidence_ref": ""},
        "P12": {"status": "answered", "answer": ["RBI"], "note": "", "evidence_ref": ""},
    }
    overlays = evaluate_regulatory_overlay(
        profile=profile,
        responses_by_id=responses,
        soa_rows=[],
        reference_date=date(2026, 12, 14),
    )
    assert len(overlays) == 1
    in_pack = overlays[0]
    assert in_pack["code"] == "IN"

    eff_by_id = {ed["id"]: ed for ed in in_pack["effective_dates"]}
    # 2025-11-13 and 2026-11-13 are in force on 2026-12-14
    assert eff_by_id["dpdp_phase_1"]["status"] == "in force"
    assert eff_by_id["dpdp_phase_1"]["days_remaining"] == 0
    assert eff_by_id["dpdp_phase_2"]["status"] == "in force"
    assert eff_by_id["dpdp_phase_2"]["days_remaining"] == 0

    # 2027-05-13 is upcoming with exact days remaining
    assert eff_by_id["dpdp_phase_3"]["status"] == "upcoming"
    assert eff_by_id["dpdp_phase_3"]["days_remaining"] == (date(2027, 5, 13) - date(2026, 12, 14)).days

    ob_by_id = {ob["id"]: ob for ob in in_pack["obligations"]}
    assert ob_by_id["IN-DPDP-04"]["applicable"] is False  # P06=No
    assert ob_by_id["IN-FIN-01"]["applicable"] is True  # Sector FIN + RBI


def test_dpdp_phase_3_becomes_in_force_after_2027_05_13():
    profile = {"operating_countries": ["IN"], "data_subject_countries": ["IN"], "sectors": [], "ai_roles": ["none"]}
    overlays = evaluate_regulatory_overlay(
        profile=profile,
        responses_by_id={},
        soa_rows=[],
        reference_date=date(2027, 6, 1),
    )
    eff_by_id = {ed["id"]: ed for ed in overlays[0]["effective_dates"]}
    assert eff_by_id["dpdp_phase_3"]["status"] == "in force"
    assert eff_by_id["dpdp_phase_3"]["days_remaining"] == 0
