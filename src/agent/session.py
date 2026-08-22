"""Session context and multi-turn state management."""

from typing import Dict, Optional, List
from datetime import datetime
from src.models import SessionState, Message

class SessionManager:
    def __init__(self):
        self._sessions: Dict[str, SessionState] = {}

    def get_or_create(self, session_id: str) -> SessionState:
        """Retrieve existing session or initialize a fresh isolated session."""
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionState(session_id=session_id)
        return self._sessions[session_id]

    def add_user_message(self, session_id: str, content: str) -> SessionState:
        session = self.get_or_create(session_id)
        msg = Message(
            role="user",
            content=content,
            timestamp=datetime.utcnow().isoformat(),
        )
        session.messages.append(msg)
        return session

    def add_assistant_message(self, session_id: str, content: str) -> SessionState:
        session = self.get_or_create(session_id)
        msg = Message(
            role="assistant",
            content=content,
            timestamp=datetime.utcnow().isoformat(),
        )
        session.messages.append(msg)
        return session

    def update_context(
        self,
        session_id: str,
        last_order_id: Optional[str] = None,
        last_topic: Optional[str] = None,
    ):
        session = self.get_or_create(session_id)
        if last_order_id:
            session.last_order_id = last_order_id
        if last_topic:
            session.last_topic = last_topic

    def clear(self, session_id: str):
        if session_id in self._sessions:
            del self._sessions[session_id]
