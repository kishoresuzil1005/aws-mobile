import uuid
import enum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class ActionStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class AutomationAction(Base):
    __tablename__ = "automation_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String, nullable=False)
    action_type = Column(String, nullable=False) # restart, scale_up, etc.
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False, index=True)
    status = Column(Enum(ActionStatus), default=ActionStatus.PENDING, index=True)
    
    triggered_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    triggered_by_alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.id"), nullable=True)
    
    executed_at = Column(DateTime(timezone=True), nullable=True)
    logs = Column(Text, nullable=True)
    
    resource = relationship("Resource", back_populates="automation_actions")
