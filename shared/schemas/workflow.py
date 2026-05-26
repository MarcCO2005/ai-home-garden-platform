import uuid
from datetime import datetime
from typing import Optional, Any
from shared.schemas.base import BaseSchema


class WorkflowRunCreate(BaseSchema):
    graph_name: str
    status: str = "pending"
    keywords: list[str] = []


class WorkflowRunRead(BaseSchema):
    id: uuid.UUID
    graph_name: str
    status: str
    checkpoint_data: Optional[dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime


class AgentLogRead(BaseSchema):
    id: uuid.UUID
    workflow_run_id: Optional[uuid.UUID]
    agent_name: str
    score: Optional[float]
    duration_ms: Optional[int]
    error: Optional[str]
    created_at: datetime
