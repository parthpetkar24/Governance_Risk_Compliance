from __future__ import annotations

import io
import re
from dataclasses import dataclass

ISO_27001_EXPECTED_TOTAL = 93
ISO_27001_EXPECTED_THEMES = {
    "Organizational": 37,
    "People": 8,
    "Physical": 14,
    "Technological": 34,
}

ISO_42001_EXPECTED_TOTAL = 38
ISO_42001_OBJECTIVES = {
    "A.2": "A.2 Policies related to AI",
    "A.3": "A.3 Internal organization",
    "A.4": "A.4 Resources for AI systems",
    "A.5": "A.5 Assessing impacts of AI systems",
    "A.6": "A.6 AI system life cycle",
    "A.7": "A.7 Data for AI systems",
    "A.8": "A.8 Information for interested parties",
    "A.9": "A.9 Use of AI systems",
    "A.10": "A.10 Third-party and customer relationships",
}


@dataclass
class ParsedControl:
    standard: str
    control_id: str
    title: str
    statement: str
    theme: str
    sort_order: int


@dataclass
class ParseResult:
    standard: str
    controls: list[ParsedControl]
    parsed_count: int
    expected_count: int
    theme_counts: dict[str, int]
    warnings: list[str]
    status: str  # parsed | warning


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text using PyMuPDF first, falling back to pdfplumber and pypdf."""
    try:
        import fitz  # PyMuPDF

        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            pages = [page.get_text("text") for page in doc]
        text = "\n".join(pages)
        if text.strip():
            return text
    except ImportError:
        pass
    except Exception:
        pass

    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        text = "\n".join(pages)
        if text.strip():
            return text
    except ImportError:
        pass
    except Exception:
        pass

    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages)
    except Exception as exc:
        raise RuntimeError("Unable to extract text from PDF using PyMuPDF, pdfplumber, or pypdf.") from exc


def _sort_key_control(cid: str) -> tuple[int, ...]:
    nums = [int(n) for n in re.findall(r"\d+", cid)]
    return tuple(nums)


def _theme_27001(cid: str) -> str:
    m = re.match(r"^A\.(\d+)\.", cid)
    if not m:
        return "Organizational"
    major = int(m.group(1))
    return {
        5: "Organizational",
        6: "People",
        7: "Physical",
        8: "Technological",
    }.get(major, "Organizational")


def _theme_42001(cid: str) -> str:
    m = re.match(r"^(A\.\d+)\.", cid)
    if not m:
        return "A.2 Policies related to AI"
    prefix = m.group(1)
    return ISO_42001_OBJECTIVES.get(prefix, prefix)


def _clean_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _parse_controls_from_text(text: str, standard: str) -> list[ParsedControl]:
    """
    Parse Annex A control lines and subsequent statement/purpose lines.
    Supports both 'A.5.1 Title' and '5.1 Title' (within Annex A) for 27001,
    and 'A.2.2 Title' / 'A.6.1.2 Title' for 42001.
    """
    lines = [_clean_line(ln) for ln in text.splitlines() if _clean_line(ln)]

    if standard == "ISO27001":
        pattern = re.compile(r"^(?:A\.)?([5-8]\.(?:[1-9]|[1-3]\d))\b[\s:\-–—]*(.+)$")
    else:
        pattern = re.compile(r"^(A\.(?:[2-9]|10)\.\d+(?:\.\d+)?)\b[\s:\-–—]*(.+)$")

    # Skip table-of-contents lines that end with page numbers like "... 14"
    toc_trailing_page = re.compile(r"\.{2,}\s*\d+$")

    found: dict[str, dict[str, str]] = {}
    current_id: str | None = None
    statement_buf: list[str] = []

    def flush_statement() -> None:
        nonlocal statement_buf
        if current_id and statement_buf and current_id in found:
            joined = " ".join(statement_buf).strip()
            if joined and not found[current_id]["statement"]:
                found[current_id]["statement"] = joined[:1200]
        statement_buf = []

    for line in lines:
        if toc_trailing_page.search(line):
            continue
        m = pattern.match(line)
        if m:
            raw_id = m.group(1)
            cid = raw_id if raw_id.startswith("A.") else f"A.{raw_id}"
            title = m.group(2).strip(" -–—:")
            # Ignore pure cross-reference lines or short noise
            if len(title) < 3 or re.match(r"^\d+$", title):
                continue

            # Validate ranges for 27001
            if standard == "ISO27001":
                parts = cid.split(".")
                major, minor = int(parts[1]), int(parts[2])
                max_minor = {5: 37, 6: 8, 7: 14, 8: 34}.get(major, 0)
                if minor < 1 or minor > max_minor:
                    continue
            else:
                # For 42001, ignore objective header lines like "A.2 Policies related to AI" (only 2 segments)
                if cid.count(".") < 2:
                    continue

            flush_statement()
            current_id = cid
            if cid not in found:
                found[cid] = {"title": title, "statement": ""}
            continue

        if current_id:
            if re.match(r"^(Control|Purpose|Statement|Guidance)\b[:\s]*", line, re.IGNORECASE):
                cleaned = re.sub(r"^(Control|Purpose|Statement)\b[:\s]*", "", line, flags=re.IGNORECASE).strip()
                if cleaned:
                    statement_buf.append(cleaned)
            elif len(statement_buf) < 4 and not line.lower().startswith("annex "):
                # Capture short continuation of control statement/purpose
                if len(line) > 12:
                    statement_buf.append(line)

    flush_statement()

    ordered_ids = sorted(found.keys(), key=_sort_key_control)
    controls: list[ParsedControl] = []
    for idx, cid in enumerate(ordered_ids):
        theme = _theme_27001(cid) if standard == "ISO27001" else _theme_42001(cid)
        controls.append(
            ParsedControl(
                standard=standard,
                control_id=cid,
                title=found[cid]["title"],
                statement=found[cid]["statement"],
                theme=theme,
                sort_order=idx,
            )
        )
    return controls


def parse_iso_pdf(pdf_bytes: bytes, standard: str) -> ParseResult:
    """Parse and validate an ISO/IEC 27001:2022 or ISO/IEC 42001:2023 PDF."""
    if standard not in {"ISO27001", "ISO42001"}:
        raise ValueError(f"Unsupported standard: {standard}")

    text = extract_text_from_pdf(pdf_bytes)
    controls = _parse_controls_from_text(text, standard)

    theme_counts: dict[str, int] = {}
    for c in controls:
        theme_counts[c.theme] = theme_counts.get(c.theme, 0) + 1

    warnings: list[str] = []
    if standard == "ISO27001":
        expected = ISO_27001_EXPECTED_TOTAL
        if len(controls) != expected:
            warnings.append(
                f"Expected {expected} controls for ISO/IEC 27001:2022 Annex A, parsed {len(controls)}."
            )
        for theme_name, exp_cnt in ISO_27001_EXPECTED_THEMES.items():
            actual = theme_counts.get(theme_name, 0)
            if actual != exp_cnt:
                warnings.append(f"Theme '{theme_name}': expected {exp_cnt} controls, parsed {actual}.")
    else:
        expected = ISO_42001_EXPECTED_TOTAL
        if len(controls) != expected:
            warnings.append(
                f"Expected {expected} controls for ISO/IEC 42001:2023 Annex A, parsed {len(controls)}."
            )
        for prefix, label in ISO_42001_OBJECTIVES.items():
            if theme_counts.get(label, 0) == 0:
                warnings.append(f"Objective '{label}' ({prefix}) has 0 parsed controls.")

    status = "parsed" if not warnings else "warning"
    return ParseResult(
        standard=standard,
        controls=controls,
        parsed_count=len(controls),
        expected_count=expected,
        theme_counts=theme_counts,
        warnings=warnings,
        status=status,
    )
