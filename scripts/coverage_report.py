#!/usr/bin/env python3
"""
Check control coverage across data/controls_seed.json and data/questions.json,
and emit docs/coverage_report.md.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED_PATH = ROOT / "data" / "controls_seed.json"
QUESTIONS_PATH = ROOT / "data" / "questions.json"
REPORT_PATH = ROOT / "docs" / "coverage_report.md"


def main() -> None:
    seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))

    mapped_27001: dict[str, list[str]] = {}
    mapped_42001: dict[str, list[str]] = {}

    for q in questions:
        for cid in q["maps"].get("iso27001", []):
            mapped_27001.setdefault(cid, []).append(q["id"])
        for cid in q["maps"].get("iso42001", []):
            mapped_42001.setdefault(cid, []).append(q["id"])

    controls_27001 = [c["id"] for c in seed["iso27001"]]
    controls_42001 = [c["id"] for c in seed["iso42001"]]

    unmapped_27001 = [cid for cid in controls_27001 if cid not in mapped_27001]
    unmapped_42001 = [cid for cid in controls_42001 if cid not in mapped_42001]

    lines = [
        "# Control Coverage Report",
        "",
        f"- ISO/IEC 27001:2022 controls in seed: **{len(controls_27001)}** (mapped: **{len(controls_27001) - len(unmapped_27001)}**, unmapped: **{len(unmapped_27001)}**)",
        f"- ISO/IEC 42001:2023 controls in seed: **{len(controls_42001)}** (mapped: **{len(controls_42001) - len(unmapped_42001)}**, unmapped: **{len(unmapped_42001)}**)",
        "",
        "## Unmapped ISO/IEC 27001:2022 Controls",
        *( [f"- `{cid}`" for cid in unmapped_27001] if unmapped_27001 else ["- None (100% coverage)"] ),
        "",
        "## Unmapped ISO/IEC 42001:2023 Controls",
        *( [f"- `{cid}`" for cid in unmapped_42001] if unmapped_42001 else ["- None (100% coverage)"] ),
        "",
    ]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Coverage report written -> {REPORT_PATH}")
    print(f"27001 unmapped: {unmapped_27001}")
    print(f"42001 unmapped: {unmapped_42001}")


if __name__ == "__main__":
    main()
