from typing import List, Optional
from pydantic import BaseModel, UUID4
from datetime import datetime
from app.models.incident import IncidentStatus, IncidentSeverity

class IncidentBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: IncidentStatus = IncidentStatus.OPEN
    severity: IncidentSeverity = IncidentSeverity.MEDIUM
    resource_id: Optional[UUID4] = None

class IncidentCreate(IncidentBase):
    pass

class IncidentUpdate(BaseModel):
    status: Optional[IncidentStatus] = None
    severity: Optional[IncidentSeverity] = None
    resolved_at: Optional[datetime] = None

class Incident(IncidentBase):
    id: UUID4
    created_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True
