import uuid
import enum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class ProviderEnum(str, enum.Enum):
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"

class CloudAccount(Base):
    __tablename__ = "cloud_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)
    provider = Column(Enum(ProviderEnum), nullable=False)
    account_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    credentials_encrypted = Column(String, nullable=False)
    status = Column(String, default="active")
    monthly_budget_limit = Column(Numeric(10, 2), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    resources = relationship("Resource", back_populates="cloud_account")
    cost_reports = relationship("CostReport", back_populates="cloud_account")
