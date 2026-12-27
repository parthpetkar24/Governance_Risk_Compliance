#!/usr/bin/env python3
"""
Generate synthetic ISO/IEC 27001:2022 (93 controls) and ISO/IEC 42001:2023 (38 controls)
sample PDFs from data/controls_seed.json for local testing and verification.
Never contains copyrighted ISO standard text.
"""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
SEED_PATH = ROOT / "data" / "controls_seed.json"
OUT_DIR = ROOT / "scripts" / "sample_pdfs"


def build_pdf_bytes(title: str, controls: list[dict], limit: int | None = None) -> bytes:
    import io

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 48

    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, title)
    y -= 24

    items = controls[:limit] if limit is not None else controls
    c.setFont("Helvetica", 10)
    for item in items:
        if y < 72:
            c.showPage()
            y = height - 48
            c.setFont("Helvetica", 10)
        line = f"{item['id']} {item['title']}"
        c.drawString(40, y, line)
        y -= 14
        c.drawString(54, y, f"Control: Synthetic test statement for {item['id']} ({item['theme']}).")
        y -= 18

    c.save()
    return buf.getvalue()


def main() -> None:
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    pdf_27 = build_pdf_bytes("Synthetic ISO/IEC 27001:2022 Annex A Sample", seed["iso27001"])
    pdf_42 = build_pdf_bytes("Synthetic ISO/IEC 42001:2023 Annex A Sample", seed["iso42001"])

    (OUT_DIR / "sample_iso27001_synthetic.pdf").write_bytes(pdf_27)
    (OUT_DIR / "sample_iso42001_synthetic.pdf").write_bytes(pdf_42)
    print(f"Generated synthetic sample PDFs in {OUT_DIR}")


if __name__ == "__main__":
    main()
