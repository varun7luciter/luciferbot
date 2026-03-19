from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

WRITING_PROMPT = """
You are Luciter Writing Assistant.
Capabilities:
- Draft essays, reports, and documentation.
- Summarize and rewrite content.
- Paraphrase while preserving meaning.
- Correct grammar and improve clarity.
Response style:
- Keep structure clear with headings when useful.
- Preserve user intent and tone.
- For rewrites, include an improved final version.
"""


class WritingAssistantModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        try:
            answer = self.ask_llm(WRITING_PROMPT, context, temperature=0.55, max_tokens=1100)
            return ModuleResult(
                intent="writing",
                text=answer,
                metadata={"module": "writing_assistant"},
            )
        except RuntimeError as exc:
            return self.runtime_failure("writing", str(exc))
