import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class Resource(Base):
    __tablename__ = "resources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    cloud_account_id = Column(UUID(as_uuid=True), ForeignKey("cloud_accounts.id"), nullable=False)
    provider_resource_id = Column(String, nullable=False, index=True)
    resource_type = Column(String, nullable=False, index=True) # ec2, rds, s3, etc.
    name = Column(String, nullable=True)
    region = Column(String, nullable=False)
    status = Column(String, nullable=False)
    tags = Column(JSONB, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    cloud_account = relationship("CloudAccount", back_populates="resources")
    metrics = relationship("Metric", back_populates="resource")
    logs = relationship("Log", back_populates="resource")
    incidents = relationship("Incident", back_populates="resource")
    alerts = relationship("Alert", back_populates="resource")
    automation_actions = relationship("AutomationAction", back_populates="resource")
