from typing import List, Optional
from pydantic import BaseModel, UUID4
from datetime import datetime

class MetricBase(BaseModel):
    metric_name: str
    value: float
    timestamp: datetime

class MetricCreate(MetricBase):
    resource_id: UUID4

class Metric(MetricBase):
    id: UUID4
    resource_id: UUID4

    class Config:
        from_attributes = True

class MetricSeries(BaseModel):
    resource_id: UUID4
    metric_name: str
    series: List[Metric]
