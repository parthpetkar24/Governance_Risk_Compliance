#!/usr/bin/env python3
"""
Compile data/question_bank.md into data/questions.json.

Picks up any `## Module <CODE>: <Title>` section with the 4-column table
(| ID | Question | Type | Maps to |) without requiring code changes when
new sector modules are appended.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_MD = ROOT / "data" / "question_bank.md"
OUT_JSON = ROOT / "data" / "questions.json"

TYPE_MAP = {
    "Y/N": "yesno",
    "S": "single",
    "M": "multi",
    "T": "text",
    "N": "number",
    "L": "scale",
}

CORE_MODULES = {"C", "AI", "P"}

EVIDENCE_HINTS = {
    "yesno": "Link policy, procedure, or system screenshot.",
    "single": "Reference governance document or configuration record.",
    "multi": "Provide system list, architecture diagram, or register.",
    "text": "Provide policy, register, audit report, or ticket ID.",
    "number": "Provide metric report or inventory export.",
    "scale": "Provide maturity assessment or review minutes.",
}

REG_REF_KEYWORDS = {
    "IN_DPDP": ("India", "DPDP", "parental", "consent", "grievance", "erasure", "personal data", "notice"),
    "IN_CERTIN": ("CERT-In", "breach", "incident", "logs", "time synchronisation"),
    "IN_FIN": ("RBI", "SEBI", "IRDAI", "eKYC", "cardholder"),
    "IN_HLT": ("NABH", "clinical", "health data", "telemedicine"),
    "EU_GDPR": ("EU", "UK", "records of processing"),
}


def extract_options(text: str, qtype: str) -> tuple[str, list[str]]:
    """Extract parenthetical choice options for S/M/L questions when present."""
    if qtype == "scale":
        return text, ["0 - None", "1 - Ad hoc", "2 - Defined", "3 - Implemented", "4 - Measured"]
    if qtype not in {"single", "multi"}:
        return text, []

    # Look for parenthetical lists like "(1-10, 11-50, ...)"
    matches = list(re.finditer(r"\(([^()]{4,})\)", text))
    for match in matches:
        inner = match.group(1)
        if "," in inner:
            # Handle "A, B or C" at the end
            parts = [p.strip() for p in inner.split(",") if p.strip()]
            expanded: list[str] = []
            for idx, part in enumerate(parts):
                if idx == len(parts) - 1 and " or " in part and not part.startswith("or "):
                    sub = [s.strip() for s in part.split(" or ") if s.strip()]
                    expanded.extend(sub)
                else:
                    expanded.append(part)
            return text, expanded
    if qtype == "multi" and "which countries" in text.lower():
        return text, [
            "India",
            "European Union (EEA)",
            "United Kingdom",
            "Singapore",
            "United Arab Emirates",
            "United States",
            "Other",
        ]
    return text, []


def parse_maps(raw_maps: str) -> tuple[list[str], list[str], list[str]]:
    """Parse control IDs into iso27001, iso42001, and clauseRefs."""
    iso27001: list[str] = []
    iso42001: list[str] = []
    clauses: list[str] = []

    for token in [t.strip() for t in raw_maps.split(",") if t.strip()]:
        if token.lower().startswith("clause"):
            clauses.append(token)
            continue
        if token.startswith("A."):
            iso42001.append(token)
            continue
        range_match = re.match(r"^(\d+)\.(\d+)\s+to\s+(\d+)\.(\d+)$", token, re.IGNORECASE)
        if range_match:
            c1, start, c2, end = (
                int(range_match.group(1)),
                int(range_match.group(2)),
                int(range_match.group(3)),
                int(range_match.group(4)),
            )
            if c1 == c2:
                for n in range(start, end + 1):
                    iso27001.append(f"A.{c1}.{n}")
                continue
        if re.match(r"^\d+\.\d+$", token):
            iso27001.append(f"A.{token}")
    return iso27001, iso42001, clauses


def infer_reg_refs(text: str, module_code: str) -> list[str]:
    refs: list[str] = []
    lower = text.lower()
    for ref, kws in REG_REF_KEYWORDS.items():
        if any(kw.lower() in lower for kw in kws):
            refs.append(ref)
    if module_code == "P" and "IN_DPDP" not in refs:
        refs.append("IN_DPDP")
    return sorted(set(refs))


def infer_show_if(qid: str, module_code: str, text: str) -> dict | None:
    if qid == "P15" or "show if AI module is on" in text:
        return {"aiModuleActive": True}
    if module_code == "AI" and qid != "AI01":
        return {"aiModuleActive": True}
    if module_code not in CORE_MODULES:
        return {"sectorSelected": module_code}
    return None


def infer_risk_signal(qid: str, text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in ("breach", "incident", "scada", "medical", "children", "biometric", "privileged")):
        return "High"
    if any(w in lower for w in ("policy", "backup", "encrypt", "audit", "consent", "impact", "third-party")):
        return "Medium"
    return "Standard"


def parse_markdown(md_text: str) -> list[dict]:
    questions: list[dict] = []
    current_module_code: str | None = None
    current_module_title: str | None = None

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        heading = re.match(r"^##\s+Module\s+([A-Z0-9_]+):\s*(.+)$", line)
        if heading:
            current_module_code = heading.group(1).strip()
            current_module_title = heading.group(2).strip()
            continue

        if not current_module_code:
            continue

        if line.startswith("|") and not line.startswith("| ID") and not line.startswith("| ---"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 4:
                continue
            qid, text, raw_type, raw_maps = cells[0], cells[1], cells[2], cells[3]
            if not qid or qid == "ID":
                continue

            qtype = TYPE_MAP.get(raw_type.upper(), "text")
            clean_text, options = extract_options(text, qtype)
            iso27001, iso42001, clauses = parse_maps(raw_maps)

            module_group = (
                "Core"
                if current_module_code == "C"
                else "AI governance"
                if current_module_code == "AI"
                else "Privacy and regulation"
                if current_module_code == "P"
                else "Sector"
            )

            sector = None if current_module_code in CORE_MODULES else current_module_code
            help_text = (
                f"Module {current_module_code}: {current_module_title}."
                + (f" Related management clauses: {', '.join(clauses)}." if clauses else "")
            )

            questions.append(
                {
                    "id": qid,
                    "module": module_group,
                    "moduleCode": current_module_code,
                    "moduleTitle": current_module_title,
                    "sector": sector,
                    "text": clean_text,
                    "type": qtype,
                    "options": options,
                    "help": help_text,
                    "evidenceHint": EVIDENCE_HINTS.get(qtype, "Attach reference or note."),
                    "showIf": infer_show_if(qid, current_module_code, clean_text),
                    "maps": {
                        "iso27001": iso27001,
                        "iso42001": iso42001,
                        "clauses": clauses,
                    },
                    "riskSignal": infer_risk_signal(qid, clean_text),
                    "regRefs": infer_reg_refs(clean_text, current_module_code),
                }
            )
    return questions


def main() -> None:
    md_text = BANK_MD.read_text(encoding="utf-8")
    questions = parse_markdown(md_text)
    OUT_JSON.write_text(json.dumps(questions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {len(questions)} questions -> {OUT_JSON}")


if __name__ == "__main__":
    main()
