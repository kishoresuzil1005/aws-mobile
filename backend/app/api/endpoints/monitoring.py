from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.api import deps
from app.models.metric import Metric as MetricModel
from app.schemas.metric import Metric as MetricSchema, MetricSeries
from pydantic import UUID4

router = APIRouter()

@router.get("/{resource_id}/series", response_model=MetricSeries)
async def get_metric_series(
    resource_id: UUID4,
    metric_name: str = Query(..., description="Name of the metric (e.g., CPUUtilization)"),
    hours: int = Query(6, description="How many hours of history to retrieve"),
    db: AsyncSession = Depends(deps.get_db),
):
    """
    Retrieve historical time-series data for a specific metric.
    """
    query = select(MetricModel).where(
        and_(
            MetricModel.resource_id == resource_id,
            MetricModel.metric_name == metric_name
        )
    ).order_by(MetricModel.timestamp.asc())
    
    result = await db.execute(query)
    metrics = result.scalars().all()
    
    return MetricSeries(
        resource_id=resource_id,
        metric_name=metric_name,
        series=metrics
    )

@router.get("/{resource_id}/latest", response_model=MetricSchema)
async def get_latest_metric(
    resource_id: UUID4,
    metric_name: str = Query(..., description="Name of the metric"),
    db: AsyncSession = Depends(deps.get_db),
):
    """
    Retrieve the most recent data point for a metric.
    """
    query = select(MetricModel).where(
        and_(
            MetricModel.resource_id == resource_id,
            MetricModel.metric_name == metric_name
        )
    ).order_by(MetricModel.timestamp.desc()).limit(1)
    
    result = await db.execute(query)
    metric = result.scalar_one_or_none()
    
    if not metric:
        raise HTTPException(status_code=404, detail="Metric not found")
        
    return metric
