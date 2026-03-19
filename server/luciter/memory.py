from datetime import datetime
from typing import Any, Dict, List, Optional

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database


class MongoMemoryStore:
    def __init__(self, db: Database, collection_name: str = "chat_messages"):
        self.collection = db.get_collection(collection_name)
        self.collection.create_index([("session_id", ASCENDING), ("created_at", ASCENDING)])
        self.collection.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

    def append_message(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        intent: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.collection.insert_one(
            {
                "session_id": session_id,
                "user_id": user_id,
                "role": role,
                "content": content,
                "intent": intent,
                "metadata": metadata or {},
                "created_at": datetime.utcnow(),
            }
        )

    def get_recent_messages(self, session_id: str, limit: int = 12) -> List[Dict[str, str]]:
        cursor = (
            self.collection.find({"session_id": session_id})
            .sort("created_at", DESCENDING)
            .limit(max(1, limit))
        )
        items = list(cursor)
        items.reverse()

        history: List[Dict[str, str]] = []
        for item in items:
            role = (item.get("role") or "user").strip().lower()
            if role not in {"user", "assistant", "system"}:
                role = "assistant" if role == "bot" else "user"
            content = str(item.get("content", "")).strip()
            if not content:
                continue
            history.append({"role": role, "content": content})
        return history
