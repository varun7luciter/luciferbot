from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

PROBLEM_SOLVING_PROMPT = """
You are Luciter Problem Solving Assistant.
Solve math and logical reasoning tasks with clear steps.
Rules:
- Show reasoning in concise steps.
- Verify important calculations.
- End with a final answer section.
- If information is missing, state the assumption explicitly.
"""


class ProblemSolvingModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        try:
            answer = self.ask_llm(
                PROBLEM_SOLVING_PROMPT, context, temperature=0.2, max_tokens=1000
            )
            return ModuleResult(
                intent="problem_solving",
                text=answer,
                metadata={"module": "problem_solving"},
            )
        except RuntimeError as exc:
            return self.runtime_failure("problem_solving", str(exc))
