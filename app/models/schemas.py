from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    pending = "pending"
    running = "running"
    complete = "complete"
    error = "error"


class ApplicationForm(BaseModel):
    applicant_name: str = Field(..., min_length=2)
    work_address: str = Field(..., min_length=5)
    property_address: str = Field(..., min_length=5)


class ProcessingStage(BaseModel):
    stage: str
    title: str
    markdown: str
    progress: int


class AgentResult(BaseModel):
    agent_name: str
    title: str
    status: AgentStatus = AgentStatus.pending
    data: Optional[Dict[str, Any]] = None
    text: Optional[str] = None
    error_message: Optional[str] = None


class ProcessingError(BaseModel):
    message: str
