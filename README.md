# Annex — GRC Statement of Applicability Builder

**Annex** is a single-page, single-user local web application that interviews an organization about how it operates, parses user-supplied licensed ISO/IEC 27001:2022 and ISO/IEC 42001:2023 PDFs (or falls back to neutral working labels), derives a Statement of Applicability (SoA), computes a date-aware regulatory compliance overlay (India DPDP first, plus selectable jurisdiction packs), and exports a formatted 7-sheet Excel workbook.

> **Draft Notice:** All generated SoA tables, regulatory statuses, and Excel workbooks are drafts for human review. Never present Annex outputs as certification, an audit result, or legal advice.

---

## Project Structure

```text
c:\GRC\
├── frontend/                  # React + TypeScript + Vite + TanStack Table
│   ├── src/
│   │   ├── styles/tokens.css  # Design tokens (Ivory #F4F0E6, Midnight #0B0F14, Lime #C8FF2E)
│   │   ├── styles/app.css     # Ledger layout, 12-column grid, editorial typography
│   │   ├── lib/               # API client (api.ts) & TypeScript types (types.ts)
│   │   ├── components/        # HeaderBand, LeftIndexRail, SectionHeader, StatusChip
│   │   └── sections/          # §1 Standards .. §6 Export
├── backend/                   # Python 3.11+ FastAPI + SQLAlchemy + openpyxl + PyMuPDF
│   ├── app/
│   │   ├── api/               # REST routes (routes.py) + auth extension stub (auth.py)
│   │   ├── parsers/           # ISO 27001 & 42001 PDF parser (PyMuPDF + pdfplumber + pypdf)
│   │   ├── engine/            # Deterministic rule engine + pluggable justification provider
│   │   ├── export/            # 7-sheet openpyxl workbook exporter
│   │   ├── regulatory/        # Date-aware jurisdiction overlay evaluator
│   │   └── models/            # SQLAlchemy ORM (db.py) & Pydantic schemas (schemas.py)
│   ├── tests/                 # pytest suite (PDF parser, rule engine, regulatory, Excel export)
│   ├── requirements.txt
│   └── pyproject.toml
├── data/
│   ├── question_bank.md       # Source-of-truth interview question bank
│   ├── questions.json         # Compiled question schema (generated from question_bank.md)
│   ├── controls_seed.json     # Neutral working labels (93 ISO 27001 + 38 ISO 42001 controls)
│   └── jurisdictions/         # in.json (full India DPDP/IT Act/CERT-In) + 6 stub packs
├── docs/
│   └── coverage_report.md     # Control-to-question coverage verification report
├── scripts/
│   ├── build_questions.py     # Compiles data/question_bank.md -> data/questions.json
│   ├── coverage_report.py     # Checks 93 + 38 control coverage -> docs/coverage_report.md
│   └── generate_sample_pdfs.py# Generates synthetic test PDFs (no copyrighted ISO text)
├── Makefile                   # Unix/macOS shortcuts (`make dev`, `make test`)
├── run.py                     # Cross-platform single-command dev launcher
├── Dockerfile                 # Multi-stage container build (Vite + FastAPI)
├── DECISIONS.md               # Recorded product and architectural decisions
└── .env.example               # Optional environment variables template
```

---

## Prerequisites

- **Python 3.11+** (verified with Python 3.11.6)
- **Node.js 20+** and **npm** (verified with Node v24.17.0 / npm 12.2.1)
- *(Optional)* **Docker** if running via container

---

## Quick Start (Local Development)

### 1. Install Backend Dependencies
Activate your virtual environment (or use `.venv` in `c:\GRC`) and install `backend/requirements.txt`:

**Windows (PowerShell):**
```powershell
cd c:\GRC
# If using your own venv (e.g. grcvenv), activate it first, then:
python -m pip install -r backend\requirements.txt
# Or install directly into .venv:
# .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

### 2. Install Frontend Dependencies
```powershell
cd c:\GRC\frontend
npm install
cd ..
```

### 3. Configure Optional Environment Variables (Optional)
Copy `.env.example` to `.env` if you want to enable an optional LLM justification provider (`LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`) or customize `ANNEX_DB_PATH`:
```powershell
Copy-Item .env.example .env
```
By default, Annex uses the deterministic `TemplateJustificationProvider` and requires no external API keys.

### 4. Run the Application (One Command)
From `c:\GRC` (with your virtual environment activated, or using `.venv`):
```powershell
python run.py
```
*(Or `make dev` on macOS/Linux where `make` is installed.)*

This starts:
- **Backend API (FastAPI):** `http://127.0.0.1:8000` (API docs at `http://127.0.0.1:8000/docs`)
- **Frontend UI (Vite):** `http://127.0.0.1:5173`

Open **`http://127.0.0.1:5173`** in your browser.

---

## Generating Synthetic Sample PDFs (Optional Demo / Testing)

To test PDF upload and count validation in **§1 Standards** without real copyrighted ISO documents, generate synthetic 93-control (ISO 27001) and 38-control (ISO 42001) PDFs:

```powershell
.\.venv\Scripts\python.exe scripts\generate_sample_pdfs.py
```

This creates:
- `scripts/sample_pdfs/sample_iso27001_synthetic.pdf`
- `scripts/sample_pdfs/sample_iso42001_synthetic.pdf`

---

## Running Automated Tests & Question Bank Scripts

### Run the full backend test suite
```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -v
```
Tests cover:
- `test_pdf_parser.py`: Synthetic 93-control ISO 27001 and 38-control ISO 42001 PDF parsing, theme counts, and incomplete-PDF warning detection.
- `test_rule_engine.py`: Deterministic inclusion/exclusion rules (`C25 = No`, third-party AI role exclusions), conflicting-signal review flags, `Edited` row preservation, and LLM citation validation.
- `test_regulatory.py`: India DPDP Act 2023 / DPDP Rules 2025 phased dates (`2025-11-13`, `2026-11-13`, `2027-05-13`), dynamic `in force` / `upcoming` / `days_remaining` computation, children's data triggers, and RBI/FIN sector hooks.
- `test_excel_export.py`: Reopens generated `.xlsx` bytes with `openpyxl`, checks all 7 sheets (`Cover`, `SoA ISO 27001`, `SoA ISO 42001`, `Responses`, `Gaps and Actions`, `Regulatory Map`, `Change Log`), live `COUNTA`/`COUNTIF` formulas on `Cover`, Midnight `#0B0F14` headers, dropdown validations, conditional formatting rules, landscape print setup, licensed-text privacy guard, and unjustified-exclusion blocking.

### Rebuild `questions.json` & Coverage Report
After editing `data/question_bank.md` (for example, adding a new `## Module <CODE>: <Title>` block):
```powershell
python scripts\build_questions.py
python scripts\coverage_report.py
```

---

## Running with Docker (Alternative)

```powershell
docker build -t annex-grc .
docker run --rm -p 8000:8000 -v ${PWD}/data:/app/data annex-grc
```
Then open `http://127.0.0.1:8000`.

---

## Key Features & Design Notes

1. **§1 Standards**: Upload licensed ISO/IEC 27001:2022 and ISO/IEC 42001:2023 PDFs. Validates 93 controls across 4 themes and 38 controls across 9 objectives (`A.2`–`A.10`). Displays warnings and an inline manual fix table when counts differ. Falls back to neutral working labels (`data/controls_seed.json`) with a clear notice. Licensed standard text is excluded from exports unless explicitly toggled on.
2. **§2 Organization**: Legal name, multi-select sectors, size band, operating & data-subject countries, AI roles, certification target (`27001`, `42001`, `both`), and scope statement.
3. **§3 Interview**: Module tabs (`Core`, `Sector`, `AI governance`, `Privacy and regulation`) with answered/total counters, conditional in-place branching, `Not sure` / `Not applicable`, notes, evidence references, and SQLite autosave.
4. **§4 Statement of Applicability**: TanStack Table with segmented standard switcher (`ISO 27001`, `ISO 42001`, `All`), 14 columns, inline editing of Applicable, Justification, Implementation status, and Control owner, `Edited` tracking with `Reset row`, column filters, search, theme grouping, keyboard row navigation, and an unjustified-exclusion checklist that blocks export until resolved.
5. **§5 Regulatory Overlay**: Ships India first (DPDP Act 2023, DPDP Rules 2025 `G.S.R. 846(E)` notified 13 Nov 2025, SPDI Rules 2011 interim regime, IT Act 2000, CERT-In 6-hour directions, RBI/SEBI/IRDAI/Health hooks) plus 6 selectable stub packs (`EU_GDPR`, `EU_AI_ACT`, `UK_GDPR`, `SG_PDPA`, `AE_PDPL`, `US_CCPA`) marked `requiresLegalReview`.
6. **§6 Export**: One-click 7-sheet Excel workbook (`Annex_SoA_<OrgName>_<YYYY-MM-DD>.xlsx`), full-state JSON download, and JSON import.
