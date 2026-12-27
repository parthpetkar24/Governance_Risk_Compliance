from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.auth import LocalUserContext, get_current_user
from app.config import SAMPLE_STATE_PATH
from app.export.excel_exporter import (
    DRAFT_DISCLAIMER,
    build_soa_workbook,
    safe_org_filename,
    validate_exclusions_have_justification,
)
from app.models.db import (
    CatalogueControlDB,
    ChangeLogDB,
    OrganizationProfileDB,
    QuestionResponseDB,
    SoARowDB,
    StandardUploadStatusDB,
    get_db,
)
from app.models.schemas import (
    ChangeLogEntryOut,
    IncludeControlTextUpdate,
    JurisdictionOverlayOut,
    ManualCatalogueUpdate,
    OrganizationProfileSchema,
    QuestionResponseIn,
    SoARowPatch,
    SoARowSchema,
    StandardKey,
    StandardStatusSchema,
    StateBundle,
)
from app.parsers.iso_pdf_parser import parse_iso_pdf
from app.regulatory.evaluator import evaluate_regulatory_overlay, load_all_jurisdiction_packs
from app.services import (
    ensure_initialized,
    get_controls_list,
    get_profile_dict,
    get_responses_dict,
    get_soa_rows_list,
    load_questions,
    load_seed,
    log_change,
    recompute_soa,
    validate_manual_counts,
)

router = APIRouter(prefix="/api")


def _build_standard_status(db: Session, standard: StandardKey) -> StandardStatusSchema:
    st = db.get(StandardUploadStatusDB, standard)
    controls = get_controls_list(db, standard)
    is_working = all(c["source"] == "seed" for c in controls) if controls else True
    return StandardStatusSchema(
        standard=standard,
        status=st.status if st else "seed",
        filename=st.filename if st else "",
        parsed_count=st.parsed_count if st else len(controls),
        expected_count=st.expected_count if st else (93 if standard == "ISO27001" else 38),
        theme_counts=json.loads(st.theme_counts_json) if st else {},
        warnings=json.loads(st.warnings_json) if st else [],
        include_control_text=bool(st.include_control_text) if st else False,
        is_working_labels=is_working,
        controls=controls,
    )


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/standards", response_model=dict[str, StandardStatusSchema])
def get_standards(db: Session = Depends(get_db)):
    ensure_initialized(db)
    return {
        "ISO27001": _build_standard_status(db, "ISO27001"),
        "ISO42001": _build_standard_status(db, "ISO42001"),
    }


@router.post("/standards/{standard}/upload", response_model=StandardStatusSchema)
async def upload_standard_pdf(
    standard: StandardKey,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    pdf_bytes = await file.read()
    try:
        parsed = parse_iso_pdf(pdf_bytes, standard)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Failed to parse PDF: {exc}") from exc

    # Replace catalogue entries for this standard in DB; never save PDF bytes
    db.query(CatalogueControlDB).filter(CatalogueControlDB.standard == standard).delete()
    for c in parsed.controls:
        db.add(
            CatalogueControlDB(
                pk=f"{standard}:{c.control_id}",
                standard=standard,
                control_id=c.control_id,
                title=c.title,
                statement=c.statement,
                theme=c.theme,
                source="pdf",
                sort_order=c.sort_order,
            )
        )

    st = db.get(StandardUploadStatusDB, standard)
    if not st:
        st = StandardUploadStatusDB(standard=standard)
        db.add(st)
    old_status = st.status
    st.status = parsed.status
    st.filename = file.filename
    st.parsed_count = parsed.parsed_count
    st.expected_count = parsed.expected_count
    st.theme_counts_json = json.dumps(parsed.theme_counts)
    st.warnings_json = json.dumps(parsed.warnings)

    log_change(
        db,
        entity_type="standard",
        entity_id=standard,
        field_name="catalogue_upload",
        old_value=old_status,
        new_value=f"{parsed.status} ({parsed.parsed_count}/{parsed.expected_count}) from {file.filename}",
        actor=user.user_id,
    )
    db.commit()
    recompute_soa(db)
    return _build_standard_status(db, standard)


@router.put("/standards/{standard}/manual", response_model=StandardStatusSchema)
def update_standard_manual(
    standard: StandardKey,
    payload: ManualCatalogueUpdate,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    controls_dicts = [c.model_dump() for c in payload.controls]
    theme_counts, warnings = validate_manual_counts(standard, controls_dicts)

    db.query(CatalogueControlDB).filter(CatalogueControlDB.standard == standard).delete()
    for idx, c in enumerate(controls_dicts):
        db.add(
            CatalogueControlDB(
                pk=f"{standard}:{c['control_id']}",
                standard=standard,
                control_id=c["control_id"],
                title=c["title"],
                statement=c.get("statement", ""),
                theme=c["theme"],
                source="manual",
                sort_order=idx,
            )
        )

    st = db.get(StandardUploadStatusDB, standard)
    if not st:
        st = StandardUploadStatusDB(standard=standard)
        db.add(st)
    st.status = "manual_fixed" if not warnings else "warning"
    st.parsed_count = len(controls_dicts)
    st.expected_count = 93 if standard == "ISO27001" else 38
    st.theme_counts_json = json.dumps(theme_counts)
    st.warnings_json = json.dumps(warnings)

    log_change(
        db,
        entity_type="standard",
        entity_id=standard,
        field_name="manual_catalogue_fix",
        old_value="",
        new_value=f"{st.status} ({st.parsed_count}/{st.expected_count})",
        actor=user.user_id,
    )
    db.commit()
    recompute_soa(db)
    return _build_standard_status(db, standard)


@router.post("/standards/{standard}/reset-seed", response_model=StandardStatusSchema)
def reset_standard_seed(
    standard: StandardKey,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    seed = load_seed()
    seed_key = "iso27001" if standard == "ISO27001" else "iso42001"
    items = seed[seed_key]
    theme_counts: dict[str, int] = {}

    db.query(CatalogueControlDB).filter(CatalogueControlDB.standard == standard).delete()
    for idx, item in enumerate(items):
        theme_counts[item["theme"]] = theme_counts.get(item["theme"], 0) + 1
        db.add(
            CatalogueControlDB(
                pk=f"{standard}:{item['id']}",
                standard=standard,
                control_id=item["id"],
                title=item["title"],
                statement="",
                theme=item["theme"],
                source="seed",
                sort_order=idx,
            )
        )

    st = db.get(StandardUploadStatusDB, standard)
    if st:
        st.status = "seed"
        st.filename = ""
        st.parsed_count = len(items)
        st.expected_count = len(items)
        st.theme_counts_json = json.dumps(theme_counts)
        st.warnings_json = "[]"

    log_change(
        db,
        entity_type="standard",
        entity_id=standard,
        field_name="reset_seed",
        old_value="",
        new_value="Working labels restored",
        actor=user.user_id,
    )
    db.commit()
    recompute_soa(db)
    return _build_standard_status(db, standard)


@router.put("/standards/{standard}/include-text", response_model=StandardStatusSchema)
def toggle_include_control_text(
    standard: StandardKey,
    payload: IncludeControlTextUpdate,
    db: Session = Depends(get_db),
):
    ensure_initialized(db)
    st = db.get(StandardUploadStatusDB, standard)
    if st:
        st.include_control_text = payload.include_control_text
        db.commit()
    return _build_standard_status(db, standard)


@router.get("/profile", response_model=OrganizationProfileSchema)
def get_profile(db: Session = Depends(get_db)):
    ensure_initialized(db)
    return get_profile_dict(db)


@router.put("/profile", response_model=OrganizationProfileSchema)
def update_profile(
    payload: OrganizationProfileSchema,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    prof = db.get(OrganizationProfileDB, 1)
    if not prof:
        prof = OrganizationProfileDB(id=1)
        db.add(prof)

    old_name = prof.name
    prof.name = payload.name
    prof.sectors_json = json.dumps(payload.sectors)
    prof.size_band = payload.size_band
    prof.operating_countries_json = json.dumps(payload.operating_countries)
    prof.data_subject_countries_json = json.dumps(payload.data_subject_countries)
    prof.ai_roles_json = json.dumps(payload.ai_roles)
    prof.certification_target = payload.certification_target
    prof.scope_statement = payload.scope_statement

    log_change(
        db,
        entity_type="profile",
        entity_id="organization",
        field_name="profile_update",
        old_value=old_name,
        new_value=payload.name or "Updated profile",
        actor=user.user_id,
    )
    db.commit()
    recompute_soa(db)
    return get_profile_dict(db)


@router.get("/questions")
def get_questions_and_responses(db: Session = Depends(get_db)):
    ensure_initialized(db)
    questions = load_questions()
    responses = get_responses_dict(db)
    return {
        "questions": questions,
        "responses": responses,
    }


@router.put("/responses/{question_id}")
def save_response(
    question_id: str,
    payload: QuestionResponseIn,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    valid_ids = {q["id"] for q in load_questions()}
    if question_id not in valid_ids:
        raise HTTPException(status_code=404, detail=f"Unknown question ID: {question_id}")

    row = db.get(QuestionResponseDB, question_id)
    old_val = row.answer_json if row else "null"
    if not row:
        row = QuestionResponseDB(question_id=question_id)
        db.add(row)

    row.answer_json = json.dumps(payload.answer)
    row.status = payload.status
    row.note = payload.note
    row.evidence_ref = payload.evidence_ref

    log_change(
        db,
        entity_type="response",
        entity_id=question_id,
        field_name="answer",
        old_value=old_val,
        new_value=f"{payload.status}: {payload.answer}",
        actor=user.user_id,
    )
    db.commit()
    recompute_soa(db)
    return {
        "question_id": question_id,
        "answer": payload.answer,
        "status": payload.status,
        "note": payload.note,
        "evidence_ref": payload.evidence_ref,
        "updated_at": row.updated_at,
    }


@router.get("/soa")
def get_soa(standard: str | None = None, db: Session = Depends(get_db)):
    ensure_initialized(db)
    rows = get_soa_rows_list(db, standard=standard)
    all_rows = get_soa_rows_list(db) if standard else rows
    unjustified = validate_exclusions_have_justification(all_rows)
    return {
        "rows": rows,
        "unjustified_exclusions": unjustified,
    }


@router.post("/soa/regenerate")
def regenerate_soa(db: Session = Depends(get_db)):
    ensure_initialized(db)
    recompute_soa(db)
    rows = get_soa_rows_list(db)
    return {
        "rows": rows,
        "unjustified_exclusions": validate_exclusions_have_justification(rows),
    }


@router.patch("/soa/{standard}/{control_id}", response_model=SoARowSchema)
def edit_soa_row(
    standard: StandardKey,
    control_id: str,
    payload: SoARowPatch,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    pk = f"{standard}:{control_id}"
    row = db.get(SoARowDB, pk)
    if not row:
        raise HTTPException(status_code=404, detail=f"Control {pk} not found.")

    edited_fields = set(json.loads(row.edited_fields_json))

    if payload.applicable is not None and payload.applicable != row.applicable:
        log_change(
            db,
            entity_type="soa_row",
            entity_id=pk,
            field_name="applicable",
            old_value="Yes" if row.applicable else "No",
            new_value="Yes" if payload.applicable else "No",
            actor=user.user_id,
        )
        row.applicable = payload.applicable
        edited_fields.add("applicable")
        if not payload.applicable and row.implementation_status != "Not applicable":
            row.implementation_status = "Not applicable"
            edited_fields.add("implementation_status")

    if payload.justification is not None and payload.justification != row.justification:
        log_change(
            db,
            entity_type="soa_row",
            entity_id=pk,
            field_name="justification",
            old_value=row.justification,
            new_value=payload.justification,
            actor=user.user_id,
        )
        row.justification = payload.justification
        edited_fields.add("justification")

    if payload.implementation_status is not None and payload.implementation_status != row.implementation_status:
        log_change(
            db,
            entity_type="soa_row",
            entity_id=pk,
            field_name="implementation_status",
            old_value=row.implementation_status,
            new_value=payload.implementation_status,
            actor=user.user_id,
        )
        row.implementation_status = payload.implementation_status
        edited_fields.add("implementation_status")

    if payload.control_owner is not None and payload.control_owner != row.control_owner:
        log_change(
            db,
            entity_type="soa_row",
            entity_id=pk,
            field_name="control_owner",
            old_value=row.control_owner,
            new_value=payload.control_owner,
            actor=user.user_id,
        )
        row.control_owner = payload.control_owner
        edited_fields.add("control_owner")

    if edited_fields:
        row.is_edited = True
        row.edited_fields_json = json.dumps(sorted(edited_fields))

    db.commit()
    rows = [r for r in get_soa_rows_list(db) if r["standard"] == standard and r["control_id"] == control_id]
    return rows[0]


@router.post("/soa/{standard}/{control_id}/reset", response_model=SoARowSchema)
def reset_soa_row(
    standard: StandardKey,
    control_id: str,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    pk = f"{standard}:{control_id}"
    row = db.get(SoARowDB, pk)
    if not row:
        raise HTTPException(status_code=404, detail=f"Control {pk} not found.")

    log_change(
        db,
        entity_type="soa_row",
        entity_id=pk,
        field_name="reset_row",
        old_value="Edited",
        new_value="Reset to derived values",
        actor=user.user_id,
    )
    recompute_soa(db, reset_pk=pk)
    rows = [r for r in get_soa_rows_list(db) if r["standard"] == standard and r["control_id"] == control_id]
    return rows[0]


@router.get("/jurisdictions")
def list_jurisdictions():
    packs = load_all_jurisdiction_packs()
    return [
        {
            "code": code,
            "jurisdiction": pack["jurisdiction"],
            "instrument": pack["instrument"],
            "requires_legal_review": bool(pack.get("requiresLegalReview", True)),
        }
        for code, pack in sorted(packs.items(), key=lambda kv: (0 if kv[0] == "IN" else 1, kv[0]))
    ]


@router.get("/regulatory", response_model=list[JurisdictionOverlayOut])
def get_regulatory_overlay(db: Session = Depends(get_db)):
    ensure_initialized(db)
    profile = get_profile_dict(db)
    responses = get_responses_dict(db)
    soa_rows = get_soa_rows_list(db)
    return evaluate_regulatory_overlay(
        profile=profile,
        responses_by_id=responses,
        soa_rows=soa_rows,
    )


@router.get("/changelog", response_model=list[ChangeLogEntryOut])
def get_changelog(limit: int = 100, db: Session = Depends(get_db)):
    ensure_initialized(db)
    entries = db.query(ChangeLogDB).order_by(ChangeLogDB.id.desc()).limit(limit).all()
    return [
        ChangeLogEntryOut(
            id=e.id,
            timestamp=e.timestamp,
            entity_type=e.entity_type,
            entity_id=e.entity_id,
            field_name=e.field_name,
            old_value=e.old_value,
            new_value=e.new_value,
            actor=e.actor,
        )
        for e in entries
    ]


@router.get("/export/excel")
def export_excel(db: Session = Depends(get_db)):
    ensure_initialized(db)
    profile = get_profile_dict(db)
    soa_rows = get_soa_rows_list(db)
    unjustified = validate_exclusions_have_justification(soa_rows)
    if unjustified:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Export blocked: excluded controls require a justification.",
                "controls": unjustified,
            },
        )

    st27 = db.get(StandardUploadStatusDB, "ISO27001")
    st42 = db.get(StandardUploadStatusDB, "ISO42001")
    include_text = bool((st27 and st27.include_control_text) or (st42 and st42.include_control_text))

    standards_status = {
        "ISO27001": _build_standard_status(db, "ISO27001").model_dump(),
        "ISO42001": _build_standard_status(db, "ISO42001").model_dump(),
    }
    questions = load_questions()
    responses = get_responses_dict(db)
    regulatory = evaluate_regulatory_overlay(profile=profile, responses_by_id=responses, soa_rows=soa_rows)
    changelog = [
        {
            "timestamp": e.timestamp,
            "entity_type": e.entity_type,
            "entity_id": e.entity_id,
            "field_name": e.field_name,
            "old_value": e.old_value,
            "new_value": e.new_value,
            "actor": e.actor,
        }
        for e in db.query(ChangeLogDB).order_by(ChangeLogDB.id.desc()).limit(500).all()
    ]

    xlsx_bytes = build_soa_workbook(
        profile=profile,
        standards_status=standards_status,
        soa_rows=soa_rows,
        questions=questions,
        responses_by_id=responses,
        regulatory_overlay=regulatory,
        change_log=changelog,
        include_control_text=include_text,
    )
    filename = safe_org_filename(profile.get("name", ""))
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/json", response_model=StateBundle)
def export_state_json(db: Session = Depends(get_db)):
    ensure_initialized(db)
    profile = get_profile_dict(db)
    responses = list(get_responses_dict(db).values())
    st27 = db.get(StandardUploadStatusDB, "ISO27001")
    st42 = db.get(StandardUploadStatusDB, "ISO42001")
    include_27 = bool(st27 and st27.include_control_text)
    include_42 = bool(st42 and st42.include_control_text)

    soa_rows = get_soa_rows_list(db)
    for row in soa_rows:
        if row["standard"] == "ISO27001" and not include_27:
            row["statement"] = ""
        if row["standard"] == "ISO42001" and not include_42:
            row["statement"] = ""

    return StateBundle(
        exported_at=datetime.now(timezone.utc).isoformat(),
        disclaimer=DRAFT_DISCLAIMER,
        profile=OrganizationProfileSchema(**profile),
        responses=responses,
        soa_rows=soa_rows,
        standards_settings={"include_27001_text": include_27, "include_42001_text": include_42},
    )


@router.post("/import/json")
def import_state_json(
    bundle: StateBundle,
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    ensure_initialized(db)
    prof = db.get(OrganizationProfileDB, 1)
    if not prof:
        prof = OrganizationProfileDB(id=1)
        db.add(prof)
    prof.name = bundle.profile.name
    prof.sectors_json = json.dumps(bundle.profile.sectors)
    prof.size_band = bundle.profile.size_band
    prof.operating_countries_json = json.dumps(bundle.profile.operating_countries)
    prof.data_subject_countries_json = json.dumps(bundle.profile.data_subject_countries)
    prof.ai_roles_json = json.dumps(bundle.profile.ai_roles)
    prof.certification_target = bundle.profile.certification_target
    prof.scope_statement = bundle.profile.scope_statement

    db.query(QuestionResponseDB).delete()
    for r in bundle.responses:
        db.add(
            QuestionResponseDB(
                question_id=r.question_id,
                answer_json=json.dumps(r.answer),
                status=r.status,
                note=r.note,
                evidence_ref=r.evidence_ref,
            )
        )

    db.commit()
    recompute_soa(db)

    # Restore manual SoA edits from bundle
    for r in bundle.soa_rows:
        if r.is_edited:
            pk = f"{r.standard}:{r.control_id}"
            row_db = db.get(SoARowDB, pk)
            if row_db:
                row_db.applicable = r.applicable
                row_db.justification = r.justification
                row_db.implementation_status = r.implementation_status
                row_db.control_owner = r.control_owner
                row_db.is_edited = True
                row_db.edited_fields_json = json.dumps(r.edited_fields)

    log_change(
        db,
        entity_type="state",
        entity_id="import",
        field_name="json_import",
        old_value="",
        new_value=f"Imported state for {bundle.profile.name or 'Organization'} ({len(bundle.responses)} responses)",
        actor=user.user_id,
    )
    db.commit()
    return {"status": "imported", "responses": len(bundle.responses)}


@router.post("/reset")
def reset_workspace(
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    """Reset standards to working-label seed, clear profile, responses, and SoA manual edits."""
    db.query(QuestionResponseDB).delete()
    db.query(SoARowDB).delete()
    db.query(CatalogueControlDB).delete()
    db.query(StandardUploadStatusDB).delete()
    db.query(OrganizationProfileDB).delete()
    db.commit()

    ensure_initialized(db)
    log_change(
        db,
        entity_type="state",
        entity_id="workspace",
        field_name="workspace_reset",
        old_value="active",
        new_value="Reset to clean initial state",
        actor=user.user_id,
    )
    db.commit()
    return {"status": "reset"}


@router.post("/sample")
def load_sample_state(
    db: Session = Depends(get_db),
    user: LocalUserContext = Depends(get_current_user),
):
    """Populate the workspace with the bundled manufacturing + SaaS + AI sample dataset."""
    if not SAMPLE_STATE_PATH.exists():
        raise HTTPException(status_code=404, detail="Sample dataset file not found.")
    raw = json.loads(SAMPLE_STATE_PATH.read_text(encoding="utf-8"))
    bundle = StateBundle(**raw)
    result = import_state_json(bundle=bundle, db=db, user=user)
    return {"status": "sample_loaded", "responses": result["responses"]}
