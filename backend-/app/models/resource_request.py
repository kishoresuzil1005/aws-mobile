import uuid
import enum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class RequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PROVISIONED = "provisioned"

class ResourceRequest(Base):
    __tablename__ = "resource_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False, index=True)
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    resource_type = Column(String, nullable=False) # e.g. "ec2", "rds"
    specs = Column(JSONB, nullable=False) # e.g. {"instance_type": "t3.medium", "region": "us-east-1"}
    
    estimated_monthly_cost = Column(Numeric(10, 2), nullable=False)
    status = Column(Enum(RequestStatus), default=RequestStatus.PENDING, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    requester = relationship("User")
    team = relationship("Team")
