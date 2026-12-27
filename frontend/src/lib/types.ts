export type StandardKey = 'ISO27001' | 'ISO42001';
export type CertificationTarget = '27001' | '42001' | 'both';
export type ResponseStatus = 'answered' | 'not_sure' | 'not_applicable' | 'unanswered';
export type ImplementationStatus =
  | 'Implemented'
  | 'Partially implemented'
  | 'Planned'
  | 'Not implemented'
  | 'Not applicable';
export type ConfidenceLevel = 'High' | 'Medium' | 'Low';

export interface CatalogueControl {
  standard: StandardKey;
  control_id: string;
  title: string;
  statement: string;
  theme: string;
  source: 'seed' | 'pdf' | 'manual';
  sort_order: number;
}

export interface StandardStatus {
  standard: StandardKey;
  status: 'seed' | 'parsed' | 'warning' | 'manual_fixed';
  filename: string;
  parsed_count: number;
  expected_count: number;
  theme_counts: Record<string, number>;
  warnings: string[];
  include_control_text: boolean;
  is_working_labels: boolean;
  controls: CatalogueControl[];
}

export interface OrganizationProfile {
  name: string;
  sectors: string[];
  size_band: string;
  operating_countries: string[];
  data_subject_countries: string[];
  ai_roles: string[];
  certification_target: CertificationTarget;
  scope_statement: string;
}

export interface Question {
  id: string;
  module: 'Core' | 'AI governance' | 'Privacy and regulation' | 'Sector';
  moduleCode: string;
  moduleTitle: string;
  sector: string | null;
  text: string;
  type: 'yesno' | 'single' | 'multi' | 'text' | 'number' | 'scale';
  options: string[];
  help: string;
  evidenceHint: string;
  showIf: { aiModuleActive?: boolean; sectorSelected?: string } | null;
  maps: {
    iso27001: string[];
    iso42001: string[];
    clauses: string[];
  };
  riskSignal: string;
  regRefs: string[];
}

export interface QuestionResponse {
  question_id: string;
  answer: string | string[] | number | null;
  status: ResponseStatus;
  note: string;
  evidence_ref: string;
  updated_at?: string | null;
}

export interface BasisItem {
  question_id: string;
  answer: unknown;
  status: string;
  note: string;
  evidence_ref: string;
}

export interface SoARow {
  standard: StandardKey;
  control_id: string;
  control_title: string;
  theme: string;
  applicable: boolean;
  justification: string;
  implementation_status: ImplementationStatus;
  basis: BasisItem[];
  risk_driver: string;
  control_owner: string;
  evidence_expected: string;
  regulatory_refs: string[];
  confidence: ConfidenceLevel;
  review_flag: boolean;
  is_edited: boolean;
  edited_fields: string[];
  statement: string;
}

export interface EffectiveDateStatus {
  id: string;
  label: string;
  date: string;
  status: 'in force' | 'upcoming';
  days_remaining: number;
  notes: string;
}

export interface RegulatoryObligation {
  id: string;
  category: string;
  summary: string;
  applicable: boolean;
  applicability_reason: string;
  effective_date_label: string;
  effective_date: string;
  in_force_status: 'in force' | 'upcoming';
  days_remaining: number;
  citation: string;
  mapped_controls: {
    iso27001: string[];
    iso42001: string[];
  };
  evidence_expected: string;
  penalty_note: string;
  gap_status: 'Addressed' | 'Partial gap' | 'Open gap' | 'Not applicable';
}

export interface JurisdictionOverlay {
  code: string;
  jurisdiction: string;
  instrument: string;
  version: string;
  last_verified: string;
  requires_legal_review: boolean;
  effective_dates: EffectiveDateStatus[];
  obligations: RegulatoryObligation[];
}

export interface JurisdictionSummary {
  code: string;
  jurisdiction: string;
  instrument: string;
  requires_legal_review: boolean;
}
