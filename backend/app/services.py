from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import QUESTIONS_PATH, SEED_PATH
from app.engine.derivation import derive_soa_rows
from app.models.db import (
    CatalogueControlDB,
    ChangeLogDB,
    OrganizationProfileDB,
    QuestionResponseDB,
    SoARowDB,
    StandardUploadStatusDB,
)
from app.parsers.iso_pdf_parser import ISO_27001_EXPECTED_THEMES, ISO_42001_OBJECTIVES


def load_questions(questions_path: Path | None = None) -> list[dict[str, Any]]:
    path = questions_path or QUESTIONS_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def load_seed(seed_path: Path | None = None) -> dict[str, Any]:
    path = seed_path or SEED_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def log_change(
    db: Session,
    *,
    entity_type: str,
    entity_id: str,
    field_name: str,
    old_value: Any,
    new_value: Any,
    actor: str = "local-user",
) -> None:
    old_s = json.dumps(old_value) if isinstance(old_value, (list, dict)) else str(old_value)
    new_s = json.dumps(new_value) if isinstance(new_value, (list, dict)) else str(new_value)
    if old_s == new_s:
        return
    db.add(
        ChangeLogDB(
            entity_type=entity_type,
            entity_id=entity_id,
            field_name=field_name,
            old_value=old_s[:1000],
            new_value=new_s[:1000],
            actor=actor,
        )
    )


def ensure_initialized(db: Session) -> None:
    """Seed controls_seed.json, standard statuses, and default profile on first run."""
    seed = load_seed()

    for std_key, seed_key, expected_cnt in (
        ("ISO27001", "iso27001", 93),
        ("ISO42001", "iso42001", 38),
    ):
        existing_count = db.query(CatalogueControlDB).filter(CatalogueControlDB.standard == std_key).count()
        if existing_count == 0:
            items = seed[seed_key]
            theme_counts: dict[str, int] = {}
            for idx, item in enumerate(items):
                theme_counts[item["theme"]] = theme_counts.get(item["theme"], 0) + 1
                db.add(
                    CatalogueControlDB(
                        pk=f"{std_key}:{item['id']}",
                        standard=std_key,
                        control_id=item["id"],
                        title=item["title"],
                        statement="",
                        theme=item["theme"],
                        source="seed",
                        sort_order=idx,
                    )
                )
            st_row = db.get(StandardUploadStatusDB, std_key)
            if not st_row:
                db.add(
                    StandardUploadStatusDB(
                        standard=std_key,
                        status="seed",
                        filename="",
                        parsed_count=len(items),
                        expected_count=expected_cnt,
                        theme_counts_json=json.dumps(theme_counts),
                        warnings_json="[]",
                        include_control_text=False,
                    )
                )

    if not db.get(OrganizationProfileDB, 1):
        db.add(OrganizationProfileDB(id=1))

    db.commit()

    if db.query(SoARowDB).count() == 0:
        recompute_soa(db)


def get_profile_dict(db: Session) -> dict[str, Any]:
    prof = db.get(OrganizationProfileDB, 1)
    if not prof:
        return {
            "name": "",
            "sectors": [],
            "size_band": "51-250",
            "operating_countries": ["IN"],
            "data_subject_countries": ["IN"],
            "ai_roles": ["none"],
            "certification_target": "both",
            "scope_statement": "",
        }
    return {
        "name": prof.name,
        "sectors": json.loads(prof.sectors_json),
        "size_band": prof.size_band,
        "operating_countries": json.loads(prof.operating_countries_json),
        "data_subject_countries": json.loads(prof.data_subject_countries_json),
        "ai_roles": json.loads(prof.ai_roles_json),
        "certification_target": prof.certification_target,
        "scope_statement": prof.scope_statement,
    }


def get_responses_dict(db: Session) -> dict[str, dict[str, Any]]:
    rows = db.query(QuestionResponseDB).all()
    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        out[r.question_id] = {
            "question_id": r.question_id,
            "answer": json.loads(r.answer_json),
            "status": r.status,
            "note": r.note,
            "evidence_ref": r.evidence_ref,
            "updated_at": r.updated_at,
        }
    return out


def get_controls_list(db: Session, standard: str | None = None) -> list[dict[str, Any]]:
    q = db.query(CatalogueControlDB)
    if standard:
        q = q.filter(CatalogueControlDB.standard == standard)
    rows = q.order_by(CatalogueControlDB.standard.asc(), CatalogueControlDB.sort_order.asc()).all()
    return [
        {
            "standard": r.standard,
            "control_id": r.control_id,
            "title": r.title,
            "statement": r.statement,
            "theme": r.theme,
            "source": r.source,
            "sort_order": r.sort_order,
        }
        for r in rows
    ]


def recompute_soa(db: Session, reset_pk: str | None = None) -> list[dict[str, Any]]:
    controls = get_controls_list(db)
    questions = load_questions()
    profile = get_profile_dict(db)
    responses = get_responses_dict(db)

    existing_rows: dict[str, dict[str, Any]] = {}
    for row in db.query(SoARowDB).all():
        if reset_pk and row.pk == reset_pk:
            continue
        existing_rows[row.pk] = {
            "applicable": row.applicable,
            "justification": row.justification,
            "implementation_status": row.implementation_status,
            "control_owner": row.control_owner,
            "is_edited": row.is_edited,
            "edited_fields": json.loads(row.edited_fields_json),
        }

    derived = derive_soa_rows(
        controls=controls,
        questions=questions,
        profile=profile,
        responses_by_id=responses,
        existing_rows=existing_rows,
    )

    for item in derived:
        row_db = db.get(SoARowDB, item["pk"])
        if not row_db:
            row_db = SoARowDB(pk=item["pk"])
            db.add(row_db)
        row_db.standard = item["standard"]
        row_db.control_id = item["control_id"]
        row_db.control_title = item["control_title"]
        row_db.theme = item["theme"]
        row_db.applicable = item["applicable"]
        row_db.justification = item["justification"]
        row_db.implementation_status = item["implementation_status"]
        row_db.basis_json = json.dumps(item["basis"])
        row_db.risk_driver = item["risk_driver"]
        row_db.control_owner = item["control_owner"]
        row_db.evidence_expected = item["evidence_expected"]
        row_db.regulatory_refs_json = json.dumps(item["regulatory_refs"])
        row_db.confidence = item["confidence"]
        row_db.review_flag = item["review_flag"]
        row_db.is_edited = item["is_edited"]
        row_db.edited_fields_json = json.dumps(item["edited_fields"])

    db.commit()
    return derived


def get_soa_rows_list(db: Session, standard: str | None = None) -> list[dict[str, Any]]:
    controls_by_pk = {
        f"{c['standard']}:{c['control_id']}": c for c in get_controls_list(db)
    }
    q = db.query(SoARowDB)
    if standard in ("ISO27001", "ISO42001"):
        q = q.filter(SoARowDB.standard == standard)
    rows = q.all()
    # Sort according to catalogue sort_order
    rows.sort(key=lambda r: (0 if r.standard == "ISO27001" else 1, controls_by_pk.get(r.pk, {}).get("sort_order", 999)))
    return [
        {
            "standard": r.standard,
            "control_id": r.control_id,
            "control_title": r.control_title,
            "theme": r.theme,
            "applicable": r.applicable,
            "justification": r.justification,
            "implementation_status": r.implementation_status,
            "basis": json.loads(r.basis_json),
            "risk_driver": r.risk_driver,
            "control_owner": r.control_owner,
            "evidence_expected": r.evidence_expected,
            "regulatory_refs": json.loads(r.regulatory_refs_json),
            "confidence": r.confidence,
            "review_flag": r.review_flag,
            "is_edited": r.is_edited,
            "edited_fields": json.loads(r.edited_fields_json),
            "statement": controls_by_pk.get(r.pk, {}).get("statement", ""),
        }
        for r in rows
    ]


def validate_manual_counts(standard: str, controls: list[dict[str, Any]]) -> tuple[dict[str, int], list[str]]:
    theme_counts: dict[str, int] = {}
    for c in controls:
        t = c["theme"]
        theme_counts[t] = theme_counts.get(t, 0) + 1
    warnings: list[str] = []
    if standard == "ISO27001":
        if len(controls) != 93:
            warnings.append(f"Expected 93 controls for ISO/IEC 27001:2022 Annex A, got {len(controls)}.")
        for t, exp in ISO_27001_EXPECTED_THEMES.items():
            if theme_counts.get(t, 0) != exp:
                warnings.append(f"Theme '{t}': expected {exp}, got {theme_counts.get(t, 0)}.")
    else:
        if len(controls) != 38:
            warnings.append(f"Expected 38 controls for ISO/IEC 42001:2023 Annex A, got {len(controls)}.")
        for prefix, label in ISO_42001_OBJECTIVES.items():
            if theme_counts.get(label, 0) == 0:
                warnings.append(f"Objective '{label}' ({prefix}) has 0 controls.")
    return theme_counts, warnings
