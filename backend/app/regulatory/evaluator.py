from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from app.config import JURISDICTIONS_DIR

COUNTRY_ALIASES = {
    "india": "IN",
    "in": "IN",
    "eu": "EU_GDPR",
    "eea": "EU_GDPR",
    "european union": "EU_GDPR",
    "european union (eea)": "EU_GDPR",
    "eu_gdpr": "EU_GDPR",
    "eu_ai_act": "EU_AI_ACT",
    "eu ai act": "EU_AI_ACT",
    "uk": "UK_GDPR",
    "united kingdom": "UK_GDPR",
    "uk_gdpr": "UK_GDPR",
    "sg": "SG_PDPA",
    "singapore": "SG_PDPA",
    "sg_pdpa": "SG_PDPA",
    "ae": "AE_PDPL",
    "uae": "AE_PDPL",
    "united arab emirates": "AE_PDPL",
    "ae_pdpl": "AE_PDPL",
    "us": "US_CCPA",
    "usa": "US_CCPA",
    "united states": "US_CCPA",
    "us_ccpa": "US_CCPA",
}


def normalize_jurisdiction_codes(raw_codes: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for item in raw_codes:
        key = item.strip().lower()
        code = COUNTRY_ALIASES.get(key, item.strip().upper())
        if code not in seen:
            seen.add(code)
            result.append(code)
        # If EU is selected by country name, also expose EU AI Act if present
        if code == "EU_GDPR" and "EU_AI_ACT" not in seen and key in ("eu", "eea", "european union", "european union (eea)"):
            seen.add("EU_AI_ACT")
            result.append("EU_AI_ACT")
    return result


def load_all_jurisdiction_packs(jurisdictions_dir: Path | None = None) -> dict[str, dict[str, Any]]:
    folder = jurisdictions_dir or JURISDICTIONS_DIR
    packs: dict[str, dict[str, Any]] = {}
    for file in sorted(folder.glob("*.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        code = data.get("code", file.stem.upper())
        packs[code] = data
    return packs


def _compute_date_status(date_str: str, ref_date: date) -> tuple[str, int]:
    eff = datetime.strptime(date_str, "%Y-%m-%d").date()
    if eff <= ref_date:
        return "in force", 0
    return "upcoming", (eff - ref_date).days


def _is_ai_active(profile: dict[str, Any], responses_by_id: dict[str, dict[str, Any]]) -> bool:
    ai01 = responses_by_id.get("AI01", {})
    if ai01.get("status") == "answered" and isinstance(ai01.get("answer"), list):
        vals = [str(v).lower() for v in ai01["answer"]]
        return bool(vals) and vals != ["none"]
    roles = [str(r).lower() for r in (profile.get("ai_roles") or [])]
    return bool(roles) and roles != ["none"]


def _evaluate_applies_when(
    cond: dict[str, Any],
    pack_code: str,
    selected_codes: set[str],
    profile: dict[str, Any],
    responses_by_id: dict[str, dict[str, Any]],
) -> tuple[bool, str]:
    reasons: list[str] = []

    if "jurisdictionSelected" in cond:
        target = cond["jurisdictionSelected"]
        if target not in selected_codes:
            return False, f"Jurisdiction {target} is not selected."
        reasons.append(f"{target} selected in profile/P01")

    if cond.get("aiModuleActive"):
        if not _is_ai_active(profile, responses_by_id):
            return False, "AI module is not active (no AI roles reported)."
        reasons.append("AI usage/development active")

    if "anyAnswerTrue" in cond:
        qids = cond["anyAnswerTrue"]
        matched = False
        for qid in qids:
            r = responses_by_id.get(qid, {})
            if r.get("status") == "answered" and str(r.get("answer")).strip().lower() in ("yes", "true", "y"):
                matched = True
                reasons.append(f"{qid}='Yes'")
        # Also support orCategoryIncludes
        cat_cond = cond.get("orCategoryIncludes", {})
        for qid, needle in cat_cond.items():
            r = responses_by_id.get(qid, {})
            ans = r.get("answer")
            if isinstance(ans, list) and any(needle.lower() in str(x).lower() for x in ans):
                matched = True
                reasons.append(f"{qid} includes '{needle}'")
        if not matched:
            return False, f"Condition not triggered ({', '.join(qids)} not affirmative)."

    if "sectorAny" in cond or "orRegulatorAny" in cond:
        sectors = {s.upper() for s in (profile.get("sectors") or [])}
        target_sectors = {s.upper() for s in cond.get("sectorAny", [])}
        p12 = responses_by_id.get("P12", {})
        p12_vals = [str(v).lower() for v in (p12.get("answer") or [])] if isinstance(p12.get("answer"), list) else []
        target_regs = [r.lower() for r in cond.get("orRegulatorAny", [])]

        sec_hit = sectors.intersection(target_sectors)
        reg_hit = [r for r in target_regs if any(r in v for v in p12_vals)]
        if not sec_hit and not reg_hit:
            return False, "Applicable only when matching sector or sector regulator (P12) is selected."
        if sec_hit:
            reasons.append(f"Sector {', '.join(sorted(sec_hit))} selected")
        if reg_hit:
            reasons.append(f"Regulator P12 includes {', '.join(reg_hit)}")

    if not reasons:
        reasons.append(f"Applies under {pack_code}")
    return True, "; ".join(reasons)


def _compute_gap_status(
    applicable: bool,
    mapped_controls: dict[str, list[str]],
    soa_by_pk: dict[str, dict[str, Any]],
) -> str:
    if not applicable:
        return "Not applicable"
    statuses: list[str] = []
    for std_key, json_key in (("ISO27001", "iso27001"), ("ISO42001", "iso42001")):
        for cid in mapped_controls.get(json_key, []):
            row = soa_by_pk.get(f"{std_key}:{cid}")
            if row and row.get("applicable", True):
                statuses.append(row.get("implementation_status", "Not implemented"))
    if not statuses:
        return "Open gap"
    if all(s == "Implemented" for s in statuses):
        return "Addressed"
    if any(s in ("Implemented", "Partially implemented") for s in statuses):
        return "Partial gap"
    return "Open gap"


def evaluate_regulatory_overlay(
    *,
    profile: dict[str, Any],
    responses_by_id: dict[str, dict[str, Any]],
    soa_rows: list[dict[str, Any]],
    reference_date: date | None = None,
    jurisdictions_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Evaluate all selected jurisdictions with date-aware status and SoA gap mapping."""
    ref_date = reference_date or date.today()
    packs = load_all_jurisdiction_packs(jurisdictions_dir)

    raw_countries = list(profile.get("operating_countries") or []) + list(profile.get("data_subject_countries") or [])
    p01 = responses_by_id.get("P01", {})
    if p01.get("status") == "answered" and isinstance(p01.get("answer"), list):
        raw_countries.extend(p01["answer"])
    p02 = responses_by_id.get("P02", {})
    if p02.get("status") == "answered" and str(p02.get("answer")).strip().lower() in ("yes", "true", "y"):
        raw_countries.append("IN")

    selected_codes = set(normalize_jurisdiction_codes(raw_countries))
    # Ship India first if nothing selected yet
    if not selected_codes:
        selected_codes.add("IN")

    soa_by_pk = {f"{r['standard']}:{r['control_id']}": r for r in soa_rows}

    # Order IN first, then alphabetically
    ordered_codes = sorted(
        [c for c in selected_codes if c in packs],
        key=lambda c: (0 if c == "IN" else 1, c),
    )

    results: list[dict[str, Any]] = []
    for code in ordered_codes:
        pack = packs[code]
        eff_dates_out: list[dict[str, Any]] = []
        eff_by_id: dict[str, dict[str, Any]] = {}
        for ed in pack.get("effectiveDates", []):
            st, days_rem = _compute_date_status(ed["date"], ref_date)
            ed_out = {
                "id": ed["id"],
                "label": ed["label"],
                "date": ed["date"],
                "status": st,
                "days_remaining": days_rem,
                "notes": ed.get("notes", ""),
            }
            eff_dates_out.append(ed_out)
            eff_by_id[ed["id"]] = ed_out

        obligations_out: list[dict[str, Any]] = []
        for ob in pack.get("obligations", []):
            ed_info = eff_by_id.get(ob.get("effectiveDateId", ""), {})
            applicable, reason = _evaluate_applies_when(
                ob.get("appliesWhen", {}),
                code,
                selected_codes,
                profile,
                responses_by_id,
            )
            mapped = ob.get("mappedControls", {"iso27001": [], "iso42001": []})
            gap_status = _compute_gap_status(applicable, mapped, soa_by_pk)
            obligations_out.append(
                {
                    "id": ob["id"],
                    "category": ob["category"],
                    "summary": ob["summary"],
                    "applicable": applicable,
                    "applicability_reason": reason,
                    "effective_date_label": ed_info.get("label", ""),
                    "effective_date": ed_info.get("date", ""),
                    "in_force_status": ed_info.get("status", "in force"),
                    "days_remaining": ed_info.get("days_remaining", 0),
                    "citation": ob.get("citation", ""),
                    "mapped_controls": mapped,
                    "evidence_expected": ob.get("evidenceExpected", ""),
                    "penalty_note": ob.get("penaltyNote", ""),
                    "gap_status": gap_status,
                }
            )

        results.append(
            {
                "code": code,
                "jurisdiction": pack["jurisdiction"],
                "instrument": pack["instrument"],
                "version": pack["version"],
                "last_verified": pack["lastVerified"],
                "requires_legal_review": bool(pack.get("requiresLegalReview", True)),
                "effective_dates": eff_dates_out,
                "obligations": obligations_out,
            }
        )

    return results
