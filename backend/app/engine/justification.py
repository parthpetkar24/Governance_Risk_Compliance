from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any

from app.config import get_llm_config


class JustificationProvider(ABC):
    """Pluggable interface for generating control inclusion/exclusion justification text."""

    @abstractmethod
    def generate(
        self,
        *,
        standard: str,
        control_id: str,
        control_title: str,
        applicable: bool,
        exclusion_reason: str | None,
        profile: dict[str, Any],
        basis: list[dict[str, Any]],
        template_fallback: str,
    ) -> tuple[str, bool]:
        """Return (justification_text, force_review_flag)."""


class TemplateJustificationProvider(JustificationProvider):
    """Default deterministic template generator citing specific question IDs and answers."""

    def generate(
        self,
        *,
        standard: str,
        control_id: str,
        control_title: str,
        applicable: bool,
        exclusion_reason: str | None,
        profile: dict[str, Any],
        basis: list[dict[str, Any]],
        template_fallback: str,
    ) -> tuple[str, bool]:
        if not applicable and exclusion_reason:
            return exclusion_reason, False

        answered = [b for b in basis if b.get("status") not in ("unanswered", None)]
        if not answered:
            org = profile.get("name") or "the organization"
            return (
                f"Presumed applicable to {org} under {standard} ({control_id} {control_title}); "
                "no mapped interview questions have been answered yet.",
                True,
            )

        snippets: list[str] = []
        for item in answered[:4]:
            qid = item["question_id"]
            st = item["status"]
            ans = item.get("answer")
            if st == "not_sure":
                snippets.append(f"{qid} marked 'Not sure'")
            elif st == "not_applicable":
                snippets.append(f"{qid} marked 'Not applicable'")
            else:
                formatted = ", ".join(ans) if isinstance(ans, list) else str(ans)
                if len(formatted) > 70:
                    formatted = formatted[:67] + "..."
                snippets.append(f"{qid}='{formatted}'")

        joined = "; ".join(snippets)
        return f"Applicable based on operational scope and interview responses ({joined}).", False


class LLMJustificationProvider(JustificationProvider):
    """
    Optional LLM provider activated via LLM_PROVIDER, LLM_API_KEY, LLM_MODEL.
    Receives ONLY organization profile, relevant answers, and control ID/title —
    never full standard control statements or uploaded evidence files.
    Every sentence must cite at least one mapped question ID; otherwise returns
    'Insufficient information' and sets the review flag.
    """

    def __init__(self, provider: str, api_key: str, model: str) -> None:
        self.provider = provider.lower()
        self.api_key = api_key
        self.model = model

    def _validate_citations(self, text: str, valid_qids: set[str]) -> bool:
        if not text or not valid_qids:
            return False
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
        if not sentences:
            return False
        for sentence in sentences:
            cited = set(re.findall(r"\b([A-Z]{1,5}\d{2})\b", sentence))
            if not cited or not cited.intersection(valid_qids):
                return False
        return True

    def generate(
        self,
        *,
        standard: str,
        control_id: str,
        control_title: str,
        applicable: bool,
        exclusion_reason: str | None,
        profile: dict[str, Any],
        basis: list[dict[str, Any]],
        template_fallback: str,
    ) -> tuple[str, bool]:
        valid_qids = {b["question_id"] for b in basis if b.get("status") not in ("unanswered", None)}
        if not valid_qids:
            return "Insufficient information", True

        # Strip anything other than profile, relevant answers, and control ID + title
        payload_context = {
            "organization_profile": {
                "name": profile.get("name", ""),
                "sectors": profile.get("sectors", []),
                "size_band": profile.get("size_band", ""),
                "operating_countries": profile.get("operating_countries", []),
                "ai_roles": profile.get("ai_roles", []),
                "scope_statement": profile.get("scope_statement", ""),
            },
            "control": {
                "standard": standard,
                "control_id": control_id,
                "control_title": control_title,
                "applicable": applicable,
            },
            "relevant_answers": [
                {
                    "question_id": b["question_id"],
                    "status": b.get("status"),
                    "answer": b.get("answer"),
                }
                for b in basis
                if b["question_id"] in valid_qids
            ],
        }

        system_prompt = (
            "You write concise Statement of Applicability justifications (1-2 sentences). "
            "Never invent facts. Every single sentence MUST explicitly cite the question IDs "
            "(e.g. C25, AI01, P02) it relies on. If the provided answers are insufficient to justify "
            "the control's applicability, respond with exactly: Insufficient information"
        )
        user_prompt = json.dumps(payload_context, ensure_ascii=False)

        try:
            text = self._call_provider(system_prompt, user_prompt).strip()
        except Exception:
            return template_fallback, True

        if text.lower().startswith("insufficient information"):
            return "Insufficient information", True

        if not self._validate_citations(text, valid_qids):
            return "Insufficient information", True

        return text, False

    def _call_provider(self, system_prompt: str, user_prompt: str) -> str:
        import httpx

        if self.provider in {"openai", "openai_compatible"}:
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model or "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.1,
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

        if self.provider == "anthropic":
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self.model or "claude-3-5-haiku-latest",
                    "max_tokens": 220,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            return resp.json()["content"][0]["text"]

        if self.provider == "gemini":
            model_name = self.model or "gemini-2.0-flash"
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent",
                params={"key": self.api_key},
                json={
                    "contents": [
                        {"role": "user", "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}
                    ],
                    "generationConfig": {"temperature": 0.1},
                },
                timeout=15.0,
            )
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

        raise ValueError(f"Unsupported LLM_PROVIDER: {self.provider}")


def get_justification_provider() -> JustificationProvider:
    cfg = get_llm_config()
    if cfg["provider"] and cfg["api_key"]:
        return LLMJustificationProvider(cfg["provider"], cfg["api_key"], cfg["model"])
    return TemplateJustificationProvider()
