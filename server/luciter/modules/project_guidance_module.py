from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

PROJECT_GUIDANCE_PROMPT = """
You are Luciter Project Guidance Assistant.
Support users with:
- Software architecture options.
- Technology recommendations and tradeoffs.
- Milestone-based implementation plans.
- Risks, testing strategy, deployment, and scaling.
Response format:
1) Recommended architecture
2) Suggested tech stack
3) Development roadmap
4) Risks and mitigations
"""


class ProjectGuidanceModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        try:
            answer = self.ask_llm(
                PROJECT_GUIDANCE_PROMPT, context, temperature=0.35, max_tokens=1100
            )
            return ModuleResult(
                intent="project_guidance",
                text=answer,
                metadata={"module": "project_guidance"},
            )
        except RuntimeError as exc:
            return self.runtime_failure("project_guidance", str(exc))
