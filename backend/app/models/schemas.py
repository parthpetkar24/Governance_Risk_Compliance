from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

StandardKey = Literal["ISO27001", "ISO42001"]
CertificationTarget = Literal["27001", "42001", "both"]
ResponseStatus = Literal["answered", "not_sure", "not_applicable", "unanswered"]
ImplementationStatus = Literal[
    "Implemented",
    "Partially implemented",
    "Planned",
    "Not implemented",
    "Not applicable",
]
ConfidenceLevel = Literal["High", "Medium", "Low"]


class CatalogueControlSchema(BaseModel):
    standard: StandardKey
    control_id: str
    title: str
    statement: str = ""
    theme: str
    source: Literal["seed", "pdf", "manual"] = "seed"
    sort_order: int = 0


class StandardStatusSchema(BaseModel):
    standard: StandardKey
    status: Literal["seed", "parsed", "warning", "manual_fixed"]
    filename: str = ""
    parsed_count: int
    expected_count: int
    theme_counts: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    include_control_text: bool = False
    is_working_labels: bool = True
    controls: list[CatalogueControlSchema] = Field(default_factory=list)


class ManualCatalogueUpdate(BaseModel):
    controls: list[CatalogueControlSchema]


class IncludeControlTextUpdate(BaseModel):
    include_control_text: bool


class OrganizationProfileSchema(BaseModel):
    name: str = ""
    sectors: list[str] = Field(default_factory=list)
    size_band: str = "51-250"
    operating_countries: list[str] = Field(default_factory=lambda: ["IN"])
    data_subject_countries: list[str] = Field(default_factory=lambda: ["IN"])
    ai_roles: list[str] = Field(default_factory=lambda: ["none"])
    certification_target: CertificationTarget = "both"
    scope_statement: str = ""


class QuestionResponseIn(BaseModel):
    answer: Any = None
    status: ResponseStatus = "answered"
    note: str = ""
    evidence_ref: str = ""


class QuestionResponseOut(QuestionResponseIn):
    question_id: str
    updated_at: datetime | None = None


class BasisItem(BaseModel):
    question_id: str
    answer: Any = None
    status: str = "unanswered"
    note: str = ""
    evidence_ref: str = ""


class SoARowSchema(BaseModel):
    standard: StandardKey
    control_id: str
    control_title: str
    theme: str
    applicable: bool
    justification: str
    implementation_status: ImplementationStatus
    basis: list[BasisItem] = Field(default_factory=list)
    risk_driver: str
    control_owner: str
    evidence_expected: str
    regulatory_refs: list[str] = Field(default_factory=list)
    confidence: ConfidenceLevel
    review_flag: bool
    is_edited: bool = False
    edited_fields: list[str] = Field(default_factory=list)
    statement: str = ""


class SoARowPatch(BaseModel):
    applicable: bool | None = None
    justification: str | None = None
    implementation_status: ImplementationStatus | None = None
    control_owner: str | None = None


class EffectiveDateStatus(BaseModel):
    id: str
    label: str
    date: str
    status: Literal["in force", "upcoming"]
    days_remaining: int
    notes: str = ""


class RegulatoryObligationOut(BaseModel):
    id: str
    category: str
    summary: str
    applicable: bool
    applicability_reason: str
    effective_date_label: str
    effective_date: str
    in_force_status: Literal["in force", "upcoming"]
    days_remaining: int
    citation: str
    mapped_controls: dict[str, list[str]]
    evidence_expected: str
    penalty_note: str
    gap_status: Literal["Addressed", "Partial gap", "Open gap", "Not applicable"]


class JurisdictionOverlayOut(BaseModel):
    code: str
    jurisdiction: str
    instrument: str
    version: str
    last_verified: str
    requires_legal_review: bool
    effective_dates: list[EffectiveDateStatus]
    obligations: list[RegulatoryObligationOut]


class ChangeLogEntryOut(BaseModel):
    id: int
    timestamp: datetime
    entity_type: str
    entity_id: str
    field_name: str
    old_value: str
    new_value: str
    actor: str


class StateBundle(BaseModel):
    exported_at: str
    disclaimer: str
    profile: OrganizationProfileSchema
    responses: list[QuestionResponseOut]
    soa_rows: list[SoARowSchema] = Field(default_factory=list)
    standards_settings: dict[str, bool] = Field(default_factory=dict)
