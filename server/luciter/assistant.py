from uuid import uuid4

from .config import Settings, load_settings
from .intent_detector import IntentDetector
from .llm_client import GroqLLMClient
from .memory import MongoMemoryStore
from .modules import (
    ChatModule,
    CodingAssistantModule,
    DataAnalysisModule,
    ImageGenerationModule,
    ProblemSolvingModule,
    ProjectGuidanceModule,
    TranslationModule,
    WritingAssistantModule,
)
from .types import AssistantContext, ModuleResult


class LuciterAssistant:
    def __init__(self, db, settings: Settings = None):
        self.settings = settings or load_settings()
        self.llm = GroqLLMClient(
            api_key=self.settings.groq_api_key,
            model=self.settings.groq_model,
            timeout_seconds=self.settings.groq_timeout_seconds,
        )
        self.memory = MongoMemoryStore(db)
        self.intent_detector = IntentDetector(
            llm=self.llm,
            llm_enabled=self.settings.intent_llm_enabled,
        )

        self.chat_module = ChatModule(self.llm)
        self.modules = {
            "chat": self.chat_module,
            "teaching": self.chat_module,
            "coding": CodingAssistantModule(self.llm),
            "writing": WritingAssistantModule(self.llm),
            "translation": TranslationModule(self.llm),
            "data_analysis": DataAnalysisModule(self.llm),
            "image_generation": ImageGenerationModule(self.llm, self.settings),
            "project_guidance": ProjectGuidanceModule(self.llm),
            "problem_solving": ProblemSolvingModule(self.llm),
        }

    def process_message(
        self,
        message: str,
        session_id: str = None,
        user_id: str = None,
        dataset=None,
        metadata=None,
    ):
        cleaned_message = (message or "").strip()
        if not cleaned_message:
            raise ValueError("Empty message")

        resolved_session_id = (session_id or "").strip() or str(uuid4())
        resolved_user_id = (user_id or "").strip() or "anonymous"
        resolved_metadata = metadata if isinstance(metadata, dict) else {}

        history = self.memory.get_recent_messages(
            resolved_session_id,
            limit=self.settings.chat_history_window,
        )
        intent_result = self.intent_detector.detect(
            message=cleaned_message,
            dataset=dataset if isinstance(dataset, dict) or isinstance(dataset, str) else None,
            metadata=resolved_metadata,
        )

        context = AssistantContext(
            message=cleaned_message,
            session_id=resolved_session_id,
            user_id=resolved_user_id,
            history=history,
            dataset=dataset if isinstance(dataset, (dict, str)) else None,
            metadata=resolved_metadata,
            intent=intent_result.intent,
        )

        module = self.modules.get(intent_result.intent, self.chat_module)
        result = self._safe_execute(module, context)

        self.memory.append_message(
            session_id=resolved_session_id,
            user_id=resolved_user_id,
            role="user",
            content=cleaned_message,
            intent=intent_result.intent,
            metadata=resolved_metadata,
        )
        self.memory.append_message(
            session_id=resolved_session_id,
            user_id=resolved_user_id,
            role="assistant",
            content=result.text,
            intent=result.intent,
            metadata=result.metadata,
        )

        response_metadata = {
            "intent_confidence": intent_result.confidence,
            "intent_source": intent_result.source,
            "intent_reason": intent_result.reason,
        }
        response_metadata.update(result.metadata)

        return {
            "session_id": resolved_session_id,
            "intent": result.intent,
            "response": result.text,
            "image_url": result.image_url,
            "metadata": response_metadata,
        }

    @staticmethod
    def _safe_execute(module, context: AssistantContext) -> ModuleResult:
        try:
            return module.handle(context)
        except Exception as exc:  # pragma: no cover - emergency fallback
            return ModuleResult(
                intent="chat",
                text="Something went wrong while processing that request. Please try again.",
                metadata={"error": "module_execution_failed", "reason": str(exc)},
            )
