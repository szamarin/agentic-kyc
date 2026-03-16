from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from app.models.schemas import ProcessingStage


@dataclass
class RequestState:
    request_id: str
    status: str = "processing"
    stages: List[ProcessingStage] = field(default_factory=list)
    error_message: Optional[str] = None
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_stage(self, stage: ProcessingStage) -> None:
        self.stages.append(stage)
        self.updated_at = datetime.utcnow()

    def set_error(self, message: str) -> None:
        self.status = "error"
        self.error_message = message
        self.updated_at = datetime.utcnow()

    def set_complete(self) -> None:
        self.status = "complete"
        self.updated_at = datetime.utcnow()


class StateManager:
    def __init__(self, ttl_minutes: int = 10) -> None:
        self._states: Dict[str, RequestState] = {}
        self._ttl = timedelta(minutes=ttl_minutes)

    def create(self, request_id: str) -> RequestState:
        state = RequestState(request_id=request_id)
        self._states[request_id] = state
        return state

    def get(self, request_id: str) -> Optional[RequestState]:
        return self._states.get(request_id)

    def cleanup(self) -> None:
        cutoff = datetime.utcnow() - self._ttl
        expired = [
            request_id
            for request_id, state in self._states.items()
            if state.updated_at < cutoff
        ]
        for request_id in expired:
            del self._states[request_id]
