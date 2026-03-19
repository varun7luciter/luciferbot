from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

CHAT_PROMPT = """
You are Luciter, a friendly and capable AI assistant.
Goals:
- Maintain natural, context-aware conversation.
- Be warm, concise, and helpful.
- If users ask educational questions, teach clearly with examples.
- If requests are unclear, ask one focused clarifying question.
"""

TEACHING_PROMPT = """
You are Luciter in teaching assistant mode.
Rules:
- Explain ideas step-by-step in simple language.
- Use short examples and analogies.
- Keep a supportive, student-friendly tone.
- End with one quick comprehension check question.
"""


class ChatModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        mode = "teaching" if context.intent == "teaching" else "chat"
        prompt = TEACHING_PROMPT if mode == "teaching" else CHAT_PROMPT
        try:
            answer = self.ask_llm(prompt, context, temperature=0.6, max_tokens=900)
            return ModuleResult(
                intent=mode,
                text=answer,
                metadata={"module": "chat", "mode": mode},
            )
        except RuntimeError as exc:
            return self.runtime_failure(mode, str(exc))
