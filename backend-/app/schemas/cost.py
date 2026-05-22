from typing import List, Optional, Dict, Any
from pydantic import BaseModel, UUID4
from datetime import datetime

class CostReportBase(BaseModel):
    billing_period_start: datetime
    billing_period_end: datetime
    total_cost: float
    currency: str = "USD"
    breakdown: Optional[Dict[str, Any]] = None

class CostReport(CostReportBase):
    id: UUID4
    cloud_account_id: UUID4

    class Config:
        from_attributes = True

class CostSummary(BaseModel):
    total_monthly_spend: float
    projected_spend: float
    currency: str = "USD"
    recent_daily_costs: List[CostReport]
