import uuid
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.db.session import Base

class CostReport(Base):
    __tablename__ = "cost_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    cloud_account_id = Column(UUID(as_uuid=True), ForeignKey("cloud_accounts.id"), nullable=False, index=True)
    billing_period_start = Column(DateTime(timezone=True), nullable=False)
    billing_period_end = Column(DateTime(timezone=True), nullable=False)
    total_cost = Column(Numeric(10, 2), nullable=False)
    currency = Column(String, default="USD")
    breakdown = Column(JSONB, nullable=True)
    
    cloud_account = relationship("CloudAccount", back_populates="cost_reports")
