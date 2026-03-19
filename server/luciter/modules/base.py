from ..llm_client import GroqLLMClient
from ..types import AssistantContext, ModuleResult


class BaseAssistantModule:
    def __init__(self, llm: GroqLLMClient):
        self.llm = llm

    def ask_llm(
        self,
        system_prompt: str,
        context: AssistantContext,
        temperature: float = 0.4,
        max_tokens: int = 1100,
        include_history: bool = True,
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        if include_history:
            messages.extend(context.history[-10:])
        messages.append({"role": "user", "content": context.message})
        return self.llm.chat(messages, temperature=temperature, max_tokens=max_tokens)

    @staticmethod
    def runtime_failure(intent: str, reason: str) -> ModuleResult:
        return ModuleResult(
            intent=intent,
            text=(
                "I am unable to complete this request right now because the LLM service "
                f"failed: {reason}"
            ),
            metadata={"error": "llm_unavailable", "reason": reason},
        )
