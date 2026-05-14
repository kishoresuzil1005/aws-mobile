from typing import List, Optional
from pydantic import BaseModel, UUID4
from datetime import datetime
from app.models.automation_action import ActionStatus

class AutomationActionBase(BaseModel):
    name: str
    action_type: str
    resource_id: UUID4

class AutomationActionCreate(AutomationActionBase):
    pass

class AutomationAction(AutomationActionBase):
    id: UUID4
    status: ActionStatus
    triggered_by_user_id: Optional[UUID4] = None
    triggered_by_alert_id: Optional[UUID4] = None
    executed_at: Optional[datetime] = None
    logs: Optional[str] = None

    class Config:
        from_attributes = True
