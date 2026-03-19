import json
import re
from typing import Any, Dict, Optional

from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

TARGET_RE = re.compile(r"(?:to|into)\s+([A-Za-z][A-Za-z\s-]{1,20})", re.IGNORECASE)


class TranslationModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        target_language = self._resolve_target_language(context)
        source_text = self._extract_source_text(context.message)
        if not source_text:
            return ModuleResult(
                intent="translation",
                text="Please provide text to translate.",
                metadata={"module": "translation"},
            )

        if not target_language:
            target_language = "English"

        prompt = (
            "You are Luciter Translation Assistant.\n"
            "Detect source language automatically and translate accurately.\n"
            "Return strict JSON only with keys: "
            '{"detected_language":"", "target_language":"", "translation":"", "notes":""}.'
        )
        user_payload = {
            "target_language": target_language,
            "text": source_text,
        }
        try:
            raw = self.llm.chat(
                [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(user_payload)},
                ],
                temperature=0.1,
                max_tokens=700,
            )
        except RuntimeError as exc:
            return self.runtime_failure("translation", str(exc))

        parsed = self._parse_json(raw)
        if not parsed:
            return ModuleResult(
                intent="translation",
                text=raw,
                metadata={"module": "translation", "target_language": target_language},
            )

        detected = str(parsed.get("detected_language", "Unknown")).strip() or "Unknown"
        target = str(parsed.get("target_language", target_language)).strip() or target_language
        translated = str(parsed.get("translation", "")).strip() or raw.strip()
        notes = str(parsed.get("notes", "")).strip()

        response_text = f"Translation ({detected} -> {target}):\n{translated}"
        if notes:
            response_text = f"{response_text}\n\nNotes: {notes}"
        return ModuleResult(
            intent="translation",
            text=response_text,
            metadata={
                "module": "translation",
                "detected_language": detected,
                "target_language": target,
            },
        )

    @staticmethod
    def _resolve_target_language(context: AssistantContext) -> Optional[str]:
        target = context.metadata.get("target_language")
        if isinstance(target, str) and target.strip():
            return target.strip()

        match = TARGET_RE.search(context.message)
        if not match:
            return None
        return match.group(1).strip()

    @staticmethod
    def _extract_source_text(message: str) -> str:
        text = message.strip()
        if ":" in text and "translate" in text.lower():
            _, right = text.split(":", 1)
            return right.strip()
        if "-" in text and "translate" in text.lower():
            left, right = text.split("-", 1)
            if "translate" in left.lower():
                return right.strip()
        return text

    @staticmethod
    def _parse_json(raw: str) -> Optional[Dict[str, Any]]:
        raw = raw.strip()
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if not match:
                return None
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
