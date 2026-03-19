from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


@dataclass
class AssistantContext:
    message: str
    session_id: str
    user_id: str
    history: List[Dict[str, str]]
    dataset: Optional[Union[Dict[str, Any], str]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    intent: str = "chat"


@dataclass
class ModuleResult:
    intent: str
    text: str
    image_url: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class IntentResult:
    intent: str
    confidence: float
    source: str = "rules"
    reason: str = ""
