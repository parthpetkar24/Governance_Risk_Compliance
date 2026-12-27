from __future__ import annotations

import json
import re
from typing import Any

from app.engine.justification import JustificationProvider, TemplateJustificationProvider, get_justification_provider

DEV_27001_CONTROLS = {"A.8.25", "A.8.26", "A.8.27", "A.8.28", "A.8.29", "A.8.30"}
DEV_42001_CONTROLS = {
    "A.6.1.2",
    "A.6.1.3",
    "A.6.2.2",
    "A.6.2.3",
    "A.6.2.4",
    "A.6.2.5",
    "A.6.2.7",
}

DEFAULT_OWNER_BY_THEME = {
    "Organizational": "CISO / Security Lead",
    "People": "HR & Security Lead",
    "Physical": "Facilities & Operations Lead",
    "Technological": "Engineering & IT Lead",
    "A.2 Policies related to AI": "AI Governance Lead",
    "A.3 Internal organization": "AI Governance Lead",
    "A.4 Resources for AI systems": "AI Engineering & Data Lead",
    "A.5 Assessing impacts of AI systems": "AI Risk & Compliance Lead",
    "A.6 AI system life cycle": "AI Engineering Lead",
    "A.7 Data for AI systems": "Data Governance Lead",
    "A.8 Information for interested parties": "Product & Legal Lead",
    "A.9 Use of AI systems": "Operations & AI Lead",
    "A.10 Third-party and customer relationships": "Procurement & Legal Lead",
}

NEGATIVE_TEXT_TOKENS = (
    "no ",
    "none",
    "not implemented",
    "not in place",
    "nothing",
    "never",
    "ad hoc",
    "missing",
    "haven't",
    "do not",
    "don't",
)
PLANNED_TEXT_TOKENS = ("planned", "roadmap", "in progress", "scheduled", "will implement", "next quarter")
POSITIVE_SINGLE_CHOICES = {
    "automated through an identity provider",
    "all",
    "dedicated ciso or security manager",
    "3 - implemented",
    "4 - measured",
}
PARTIAL_SINGLE_CHOICES = {
    "manual process",
    "some",
    "part-time role",
    "outsourced",
    "2 - defined",
}
NEGATIVE_SINGLE_CHOICES = {
    "ad hoc",
    "none",
    "nobody",
    "0 - none",
    "1 - ad hoc",
}


def _normalize_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return ", ".join(str(v) for v in val).strip()
    return str(val).strip()


def _score_answer(question: dict[str, Any], resp: dict[str, Any]) -> tuple[str, float, bool]:
    """
    Evaluate a single question response.
    Returns (direction: 'positive' | 'partial' | 'planned' | 'negative' | 'uncertain', weight, has_evidence).
    """
    status = resp.get("status", "unanswered")
    ans = resp.get("answer")
    note = (resp.get("note") or "").strip()
    ev = (resp.get("evidence_ref") or "").strip()
    has_evidence = bool(ev) or len(note) >= 15

    if status == "not_sure":
        return "uncertain", 0.0, False
    if status == "not_applicable":
        return "not_applicable", 0.5, has_evidence
    if status == "unanswered" or ans in (None, "", []):
        return "unanswered", 0.0, False

    qtype = question.get("type", "text")
    risk_weight = {"High": 1.5, "Medium": 1.2, "Standard": 1.0}.get(question.get("riskSignal", "Standard"), 1.0)

    if qtype == "yesno":
        val = str(ans).strip().lower()
        if val in ("yes", "true", "y"):
            return "positive", risk_weight, has_evidence
        if val in ("no", "false", "n"):
            return "negative", risk_weight, has_evidence
        return "uncertain", 0.5, has_evidence

    if qtype in ("single", "scale"):
        val = str(ans).strip().lower()
        if val in POSITIVE_SINGLE_CHOICES:
            return "positive", risk_weight, has_evidence
        if val in PARTIAL_SINGLE_CHOICES:
            return "partial", risk_weight, has_evidence
        if val in NEGATIVE_SINGLE_CHOICES:
            return "negative", risk_weight, has_evidence
        return "partial", risk_weight * 0.8, has_evidence

    if qtype == "multi":
        items = [str(x).strip().lower() for x in ans] if isinstance(ans, list) else [str(ans).strip().lower()]
        if not items or items == ["none"]:
            return "negative", risk_weight, has_evidence
        return "positive", risk_weight, has_evidence

    # Free text or number
    text_val = _normalize_str(ans).lower()
    if any(tok in text_val for tok in PLANNED_TEXT_TOKENS):
        return "planned", risk_weight, has_evidence
    if any(text_val == tok or text_val.startswith(tok) for tok in NEGATIVE_TEXT_TOKENS):
        return "negative", risk_weight, has_evidence
    if len(text_val) >= 24:
        return "positive", risk_weight, has_evidence
    if len(text_val) >= 4:
        return "partial", risk_weight * 0.8, has_evidence
    return "uncertain", 0.5, has_evidence


def _check_exclusion(
    standard: str,
    control_id: str,
    profile: dict[str, Any],
    responses_by_id: dict[str, dict[str, Any]],
) -> tuple[bool, str | None, bool]:
    """
    Determine whether a control can be excluded.
    Returns (applicable, exclusion_reason, has_conflict).
    """
    if standard == "ISO27001":
        if control_id in DEV_27001_CONTROLS:
            c25 = responses_by_id.get("C25", {})
            c25_ans = str(c25.get("answer") or "").strip().lower()
            mfg06 = responses_by_id.get("MFG06", {})
            mfg06_ans = str(mfg06.get("answer") or "").strip().lower()

            if c25.get("status") == "answered" and c25_ans in ("no", "false", "n"):
                if mfg06.get("status") == "answered" and mfg06_ans in ("yes", "true", "y"):
                    return (
                        True,
                        None,
                        True,  # Conflict: C25=No but MFG06=Yes (connected product/firmware)
                    )
                return (
                    False,
                    f"Excluded because in-house software/system development is not performed (C25='No').",
                    False,
                )
        return True, None, False

    # ISO42001 rules
    ai_roles = [str(r).lower() for r in (profile.get("ai_roles") or [])]
    ai01 = responses_by_id.get("AI01", {})
    ai01_ans = ai01.get("answer")
    if isinstance(ai01_ans, list) and ai01.get("status") == "answered":
        roles_effective = [str(r).lower() for r in ai01_ans]
    else:
        roles_effective = ai_roles

    # Check if AI is completely unused
    if (roles_effective == ["none"] or not roles_effective) and ai01.get("status") == "answered":
        return (
            False,
            "Excluded because the organization reported no AI development, provision, deployment, or internal use (AI01='none').",
            False,
        )

    develops_or_provides = any(
        ("develop" in r or "provide" in r) for r in roles_effective
    )
    uses_third_party_only = bool(roles_effective) and not develops_or_provides and "none" not in roles_effective

    if uses_third_party_only and control_id in DEV_42001_CONTROLS:
        return (
            False,
            "Excluded because AI use is limited to third-party/internal tools without in-house AI model development or provision (AI01; A.9 and A.10 remain applicable).",
            False,
        )

    return True, None, False


def derive_soa_rows(
    *,
    controls: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    profile: dict[str, Any],
    responses_by_id: dict[str, dict[str, Any]],
    existing_rows: dict[str, dict[str, Any]] | None = None,
    justification_provider: JustificationProvider | None = None,
) -> list[dict[str, Any]]:
    """
    Deterministically derive SoA rows for all controls, preserving user-edited rows
    (marked is_edited=True) unless explicitly reset.
    """
    provider = justification_provider or get_justification_provider()
    existing_rows = existing_rows or {}

    # Build control -> mapped questions index
    questions_by_control: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for q in questions:
        for cid in q.get("maps", {}).get("iso27001", []):
            questions_by_control.setdefault(("ISO27001", cid), []).append(q)
        for cid in q.get("maps", {}).get("iso42001", []):
            questions_by_control.setdefault(("ISO42001", cid), []).append(q)

    derived: list[dict[str, Any]] = []
    for ctrl in controls:
        standard = ctrl["standard"]
        cid = ctrl["control_id"]
        pk = f"{standard}:{cid}"
        mapped_qs = questions_by_control.get((standard, cid), [])

        basis: list[dict[str, Any]] = []
        reg_refs: set[str] = set()
        risk_signals: list[str] = []
        evidence_hints: list[str] = []

        pos_score = 0.0
        neg_score = 0.0
        part_score = 0.0
        planned_hits = 0
        uncertain_hits = 0
        answered_hits = 0
        evidence_hits = 0

        for q in mapped_qs:
            qid = q["id"]
            resp = responses_by_id.get(qid, {"status": "unanswered", "answer": None, "note": "", "evidence_ref": ""})
            basis.append(
                {
                    "question_id": qid,
                    "answer": resp.get("answer"),
                    "status": resp.get("status", "unanswered"),
                    "note": resp.get("note", ""),
                    "evidence_ref": resp.get("evidence_ref", ""),
                }
            )
            for rr in q.get("regRefs", []):
                reg_refs.add(rr)
            if q.get("riskSignal"):
                risk_signals.append(q["riskSignal"])
            if q.get("evidenceHint"):
                evidence_hints.append(f"{qid}: {q['evidenceHint']}")

            direction, weight, has_ev = _score_answer(q, resp)
            if direction not in ("unanswered",):
                answered_hits += 1
            if has_ev:
                evidence_hits += 1
            if direction == "positive":
                pos_score += weight
            elif direction == "negative":
                neg_score += weight
            elif direction == "partial":
                part_score += weight
            elif direction == "planned":
                planned_hits += 1
            elif direction == "uncertain":
                uncertain_hits += 1

        applicable, exclusion_reason, has_conflict = _check_exclusion(standard, cid, profile, responses_by_id)

        # Conflict if both strong positive and strong negative signals exist across mapped questions
        if pos_score > 0 and neg_score > 0:
            has_conflict = True

        # Implementation status derivation
        if not applicable:
            impl_status = "Not applicable"
        elif answered_hits == 0:
            impl_status = "Not implemented"
        elif planned_hits > 0 and pos_score == 0:
            impl_status = "Planned"
        elif pos_score > 0 and neg_score == 0 and part_score == 0 and uncertain_hits == 0:
            impl_status = "Implemented" if evidence_hits > 0 or pos_score >= 1.2 else "Partially implemented"
        elif pos_score > 0 or part_score > 0:
            impl_status = "Partially implemented"
        elif neg_score > 0:
            impl_status = "Not implemented"
        else:
            impl_status = "Not implemented"

        # Confidence and Review flag
        if not applicable and not has_conflict:
            confidence = "High" if answered_hits > 0 else "Medium"
            review_flag = True  # Exclusions always warrant human verification
        elif has_conflict or uncertain_hits > 0 or answered_hits == 0:
            confidence = "Low"
            review_flag = True
        elif evidence_hits > 0 and answered_hits >= max(1, len(mapped_qs) // 2):
            confidence = "High"
            review_flag = False
        else:
            confidence = "Medium"
            review_flag = impl_status in ("Not implemented", "Planned")

        # Risk driver summary
        if "High" in risk_signals:
            risk_driver = "High — Regulatory / critical operational exposure"
        elif "Medium" in risk_signals:
            risk_driver = "Medium — Governance & resilience control"
        else:
            risk_driver = "Standard — Baseline management control"

        if has_conflict:
            risk_driver = "Conflict — Contradictory responses require review"

        # Template fallback justification
        tmpl_text, tmpl_review = TemplateJustificationProvider().generate(
            standard=standard,
            control_id=cid,
            control_title=ctrl["title"],
            applicable=applicable,
            exclusion_reason=exclusion_reason,
            profile=profile,
            basis=basis,
            template_fallback="",
        )
        justification_text, provider_review = provider.generate(
            standard=standard,
            control_id=cid,
            control_title=ctrl["title"],
            applicable=applicable,
            exclusion_reason=exclusion_reason,
            profile=profile,
            basis=basis,
            template_fallback=tmpl_text,
        )
        if tmpl_review or provider_review:
            review_flag = True

        # Preserve user-edited row fields if present
        existing = existing_rows.get(pk)
        if existing and existing.get("is_edited"):
            edited_fields = set(existing.get("edited_fields", []))
            final_applicable = existing["applicable"] if "applicable" in edited_fields else applicable
            final_justification = existing["justification"] if "justification" in edited_fields else justification_text
            final_status = existing["implementation_status"] if "implementation_status" in edited_fields else impl_status
            final_owner = existing["control_owner"] if "control_owner" in edited_fields else DEFAULT_OWNER_BY_THEME.get(ctrl["theme"], "Security Lead")
            is_edited = True
            edited_fields_list = sorted(edited_fields)
        else:
            final_applicable = applicable
            final_justification = justification_text
            final_status = impl_status
            final_owner = DEFAULT_OWNER_BY_THEME.get(ctrl["theme"], "Security Lead")
            is_edited = False
            edited_fields_list = []

        evidence_expected = " | ".join(evidence_hints[:3]) if evidence_hints else "Policy, procedure, and operational evidence log."

        derived.append(
            {
                "pk": pk,
                "standard": standard,
                "control_id": cid,
                "control_title": ctrl["title"],
                "theme": ctrl["theme"],
                "applicable": final_applicable,
                "justification": final_justification,
                "implementation_status": final_status,
                "basis": basis,
                "risk_driver": risk_driver,
                "control_owner": final_owner,
                "evidence_expected": evidence_expected,
                "regulatory_refs": sorted(reg_refs),
                "confidence": confidence,
                "review_flag": review_flag,
                "is_edited": is_edited,
                "edited_fields": edited_fields_list,
                "statement": ctrl.get("statement", ""),
            }
        )

    return derived
