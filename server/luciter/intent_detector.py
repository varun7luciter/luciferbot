import json
import re
from typing import Any, Dict, Optional

from .llm_client import GroqLLMClient
from .types import IntentResult

KNOWN_INTENTS = {
    "chat",
    "teaching",
    "coding",
    "writing",
    "translation",
    "data_analysis",
    "image_generation",
    "project_guidance",
    "problem_solving",
}

KEYWORD_BUCKETS = {
    "image_generation": [
        "generate image",
        "create image",
        "draw",
        "illustration",
        "poster",
        "logo",
        "artwork",
        "photo of",
        "image of",
    ],
    "data_analysis": [
        "csv",
        "dataset",
        "dataframe",
        "data analysis",
        "analyze data",
        "statistics",
        "correlation",
        "pandas",
        "numpy",
    ],
    "translation": [
        "translate",
        "translation",
        "convert to",
        "in spanish",
        "in french",
        "in hindi",
    ],
    "coding": [
        "code",
        "bug",
        "debug",
        "algorithm",
        "python",
        "javascript",
        "java",
        "c++",
        "sql",
        "html",
        "css",
        "function",
        "class",
    ],
    "writing": [
        "essay",
        "report",
        "documentation",
        "summarize",
        "summary",
        "rewrite",
        "paraphrase",
        "grammar",
        "proofread",
    ],
    "project_guidance": [
        "architecture",
        "system design",
        "tech stack",
        "roadmap",
        "project plan",
        "deployment strategy",
        "scalable",
        "microservice",
    ],
    "problem_solving": [
        "solve",
        "equation",
        "math",
        "probability",
        "logical reasoning",
        "aptitude",
        "puzzle",
    ],
    "teaching": [
        "teach",
        "explain step by step",
        "for beginner",
        "simplify",
        "help me understand",
        "how does",
        "what is",
    ],
}


class IntentDetector:
    def __init__(self, llm: Optional[GroqLLMClient] = None, llm_enabled: bool = True):
        self.llm = llm
        self.llm_enabled = llm_enabled

    def detect(
        self,
        message: str,
        dataset: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> IntentResult:
        metadata = metadata or {}
        force_intent = (metadata.get("force_intent") or "").strip().lower()
        if force_intent in KNOWN_INTENTS:
            return IntentResult(
                intent=force_intent,
                confidence=1.0,
                source="forced",
                reason="force_intent was provided by the client.",
            )

        if dataset:
            return IntentResult(
                intent="data_analysis",
                confidence=0.99,
                source="rules",
                reason="Dataset payload detected in request.",
            )

        rules_match = self._rule_based_detect(message)
        if rules_match:
            return rules_match

        llm_match = self._llm_detect(message)
        if llm_match:
            return llm_match

        return IntentResult(
            intent="chat",
            confidence=0.35,
            source="default",
            reason="No strong intent signal found.",
        )

    def _rule_based_detect(self, message: str) -> Optional[IntentResult]:
        text = message.lower()
        scores: Dict[str, int] = {}
        for intent, keywords in KEYWORD_BUCKETS.items():
            for keyword in keywords:
                if keyword in text:
                    scores[intent] = scores.get(intent, 0) + 1

        if not scores:
            return None

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        best_intent, best_score = ranked[0]
        confidence = min(0.55 + 0.12 * best_score, 0.95)
        return IntentResult(
            intent=best_intent,
            confidence=confidence,
            source="rules",
            reason=f"Matched {best_score} keyword(s) for {best_intent}.",
        )

    def _llm_detect(self, message: str) -> Optional[IntentResult]:
        if not self.llm_enabled or self.llm is None:
            return None

        system_prompt = (
            "You are an intent classifier for Luciter AI assistant.\n"
            "Return strict JSON only with this schema:\n"
            '{"intent":"chat|teaching|coding|writing|translation|data_analysis|image_generation|project_guidance|problem_solving","confidence":0.0,"reason":"short reason"}\n'
            "Do not include markdown, code fences, or extra text."
        )
        user_prompt = f"Classify this user message:\n{message}"
        try:
            raw = self.llm.chat(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
                max_tokens=160,
            )
        except RuntimeError:
            return None

        parsed = self._parse_json(raw)
        if not parsed:
            return None

        intent = str(parsed.get("intent", "")).strip().lower()
        if intent not in KNOWN_INTENTS:
            return None

        try:
            confidence = float(parsed.get("confidence", 0.5))
        except (TypeError, ValueError):
            confidence = 0.5

        confidence = max(0.0, min(1.0, confidence))
        reason = str(parsed.get("reason", "")).strip()
        return IntentResult(intent=intent, confidence=confidence, source="llm", reason=reason)

    @staticmethod
    def _parse_json(raw_text: str) -> Optional[Dict[str, Any]]:
        raw_text = raw_text.strip()
        if not raw_text:
            return None
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw_text, re.DOTALL)
            if not match:
                return None
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
