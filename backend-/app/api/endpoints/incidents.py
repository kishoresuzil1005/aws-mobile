from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api import deps
from app.models.incident import Incident as IncidentModel, IncidentStatus
from app.schemas.incident import Incident as IncidentSchema, IncidentUpdate
from pydantic import UUID4
from datetime import datetime

router = APIRouter()

@router.get("/", response_model=List[IncidentSchema])
async def get_incidents(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    status: Optional[IncidentStatus] = Query(None),
):
    """
    Retrieve all infrastructure incidents.
    """
    query = select(IncidentModel)
    if status:
        query = query.where(IncidentModel.status == status)
        
    query = query.order_by(IncidentModel.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    incidents = result.scalars().all()
    return incidents

@router.get("/{incident_id}", response_model=IncidentSchema)
async def get_incident(
    incident_id: UUID4,
    db: AsyncSession = Depends(deps.get_db),
):
    """
    Retrieve a specific incident by ID.
    """
    query = select(IncidentModel).where(IncidentModel.id == incident_id)
    result = await db.execute(query)
    incident = result.scalar_one_or_none()
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident

@router.post("/{incident_id}/resolve", response_model=IncidentSchema)
async def resolve_incident(
    incident_id: UUID4,
    db: AsyncSession = Depends(deps.get_db),
):
    """
    Mark an incident as resolved.
    """
    query = select(IncidentModel).where(IncidentModel.id == incident_id)
    result = await db.execute(query)
    incident = result.scalar_one_or_none()
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
        
    incident.status = IncidentStatus.RESOLVED
    incident.resolved_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(incident)
    return incident
