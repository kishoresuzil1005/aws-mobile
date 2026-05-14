import uuid
import enum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class AlertStatus(str, enum.Enum):
    ACTIVE = "active"
    MUTED = "muted"
    RESOLVED = "resolved"

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id"), nullable=False, index=True)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("incidents.id"), nullable=True, index=True)
    name = Column(String, nullable=False)
    condition = Column(String, nullable=False)
    status = Column(Enum(AlertStatus), default=AlertStatus.ACTIVE, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    resource = relationship("Resource", back_populates="alerts")
    incident = relationship("Incident", back_populates="alerts")
