# Architectural and Product Decisions (`DECISIONS.md`)

This document records sensible design and engineering decisions made during the implementation of **Annex: GRC SoA Builder**.

## 1. Control ID Normalization
- **ISO/IEC 27001:2022**: Part B `question_bank.md` references controls as plain numbers (e.g., `5.15`, `8.25 to 8.30`) or management system clauses (`Clause 4.3`, `Clause 6.1.2`). In the Annex A SoA table and `controls_seed.json`, Annex A controls are normalized to `A.5.15` .. `A.8.34` (93 controls). Range expressions (`8.25 to 8.30`) are expanded into `["A.8.25", "A.8.26", "A.8.27", "A.8.28", "A.8.29", "A.8.30"]`. Clause references (`Clause 4.3`, `Clause 6.1.2`) are retained in `clauseRefs` metadata for scope/risk context without inflating the 93-row Annex A count.
- **ISO/IEC 42001:2023**: Referenced with `A.` prefixes (e.g., `A.3.2`, `A.6.2.4`). All 38 Annex A controls across objectives `A.2` through `A.10` are represented in `controls_seed.json` and validated against uploaded PDFs.

## 2. Neutral Working Labels in `controls_seed.json`
- Per the prompt, `data/controls_seed.json` contains short, neutral working labels authored specifically for this fallback dataset rather than copying proprietary text from ISO/IEC 27001:2022 or ISO/IEC 42001:2023.
- The UI and Excel Cover sheet display a clear notice whenever working labels are active instead of user-supplied licensed PDF catalogues.

## 3. Question Bank Parsing & Coverage
- `scripts/build_questions.py` parses `data/question_bank.md` dynamically by detecting any `## Module <CODE>: <Title>` heading and its 4-column Markdown table (`ID | Question | Type | Maps to`), so new sector modules can be added purely by editing Markdown.
- `scripts/coverage_report.py` cross-checks `data/questions.json` against all 93 ISO 27001 and 38 ISO 42001 controls in `data/controls_seed.json` and writes `docs/coverage_report.md`.
- Any Annex A controls not initially mapped by Part B (`A.6.6`, `A.7.8`, `A.7.11`, `A.7.12`, `A.7.13`, `A.8.34`) are covered by supplemental questions (`C33`–`C35`) appended cleanly to `Module C` so every control in the 93 + 38 catalogue has 100% interview coverage (verified by `docs/coverage_report.md`).

## 4. Single-User Persistence & Auth Extension Point
- Persistence uses local SQLite (`data/annex.db` by default, configurable via `ANNEX_DB_PATH`) via SQLAlchemy.
- `backend/app/api/auth.py` provides a clean `get_current_user` dependency and ASGI middleware stub returning a local single-user context (`local-user`), leaving a non-intrusive extension point for OAuth/JWT authentication later without any login UI today.

## 5. Deterministic-First Rule Engine & Pluggable Justification Provider
- The rule engine runs purely deterministically first:
  - Default presumption: controls in selected target standard(s) are `Applicable = Yes` unless profile + interview responses justify exclusion.
  - Specific exclusion rules:
    - `C25 = No` (no in-house software/system development) excludes `A.8.25`–`A.8.30` with justification referencing `C25`.
    - `AI01` containing only third-party / internal AI use (`we deploy third-party AI in our operations`, `staff use AI tools internally`) without `we develop AI systems` or `we provide AI to others` excludes development-specific `A.6.1.2`, `A.6.1.3`, `A.6.2.2`, `A.6.2.3`, `A.6.2.4`, `A.6.2.5`, `A.6.2.7` while keeping `A.9` and `A.10` applicable.
    - `AI01 = none` (and profile AI flag off) excludes 42001 AI controls when 42001 is reviewed in `All` mode, or marks `Not applicable` if 42001 is selected with no AI usage.
    - `C16` = `SaaS only` (without `on premises` or `colocation`) lowers physical datacenter applicability (`A.7.5`, `A.7.11`) with review flag for shared-responsibility confirmation.
  - Implementation status (`Implemented`, `Partially implemented`, `Planned`, `Not implemented`, `Not applicable`) is derived from affirmative/negative/maturity answers, notes, and evidence references across mapped questions.
  - Confidence (`High`, `Medium`, `Low`) and `reviewFlag` are driven by answer completeness, `'Not sure'` selections, conflicting signals across mapped questions, and missing evidence references.
- `JustificationProvider` (`backend/app/engine/justification.py`) defaults to `TemplateJustificationProvider`. When `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL` are configured, `LLMJustificationProvider` is available while strictly receiving only organization profile, relevant question IDs/answers, and control ID/title (never full standard text or uploaded evidence files), and rejecting any output lacking `[<QuestionID>]` citations back to `'Insufficient information'` with `reviewFlag = True`.

## 6. Regulatory Overlay & Date-Aware Computation
- India (`data/jurisdictions/in.json`) implements the **DPDP Act 2023** and **DPDP Rules 2025** (G.S.R. 846(E), notified **13 November 2025**) with exact phased dates:
  - `2025-11-13`: Immediate commencement (Rules 1, 2, 17–21 — DPBI establishment).
  - `2026-11-13`: Consent Manager framework (Rule 4, S.6(9)).
  - `2027-05-13`: Core substantive Data Fiduciary obligations (Rules 3, 5–16, 22–23), with **SPDI Rules 2011** (under IT Act 2000 S.43A) continuing until then.
- Also includes **IT Act 2000**, **CERT-In Directions (28 April 2022, 6-hour reporting)**, and conditional sector hooks for **RBI**, **SEBI**, **IRDAI**, and **Health/ABDM** when selected in profile sectors or `P12`.
- Status (`in force` / `upcoming`) and `days remaining` are computed dynamically on the server from `date.today()`.
- Stub packs (`eu_gdpr`, `eu_ai_act`, `uk_gdpr`, `sg_pdpa`, `ae_pdpl`, `us_ccpa`) follow the same schema with `requiresLegalReview: true` and no fabricated citations.

## 7. Cross-Platform Single-Command Execution
- Provided both `Makefile` (`make dev` using `uv` / Python + `npm`) and `run.py` (`python run.py`) so the application starts backend (`:8000`) and frontend (`:5173`) in one command on Windows, macOS, and Linux, plus a `Dockerfile` for containerized execution.
