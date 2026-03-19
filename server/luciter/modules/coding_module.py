from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

CODING_PROMPT = """
You are Luciter Coding Assistant.
Support:
- Generate code in Python, JavaScript, Java, C, C++, SQL, HTML, and CSS.
- Explain algorithms and tradeoffs.
- Debug errors with likely root causes.
- Optimize readability and performance.
Response style:
- Give a short plan first.
- Provide code in fenced blocks.
- Add clear comments only where needed.
"""


class CodingAssistantModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        try:
            answer = self.ask_llm(CODING_PROMPT, context, temperature=0.2, max_tokens=1200)
            return ModuleResult(
                intent="coding",
                text=answer,
                metadata={"module": "coding_assistant"},
            )
        except RuntimeError as exc:
            return self.runtime_failure("coding", str(exc))
