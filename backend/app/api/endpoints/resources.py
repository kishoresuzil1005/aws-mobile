from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api import deps
from app.models.resource import Resource as ResourceModel
from app.schemas.resource import Resource as ResourceSchema

router = APIRouter()

@router.get("/", response_model=List[ResourceSchema])
async def get_resources(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    resource_type: Optional[str] = Query(None, description="Filter by resource type (ec2, rds, s3, etc.)"),
    region: Optional[str] = Query(None, description="Filter by region"),
):
    """
    Retrieve all discovered cloud resources.
    """
    query = select(ResourceModel)
    
    if resource_type:
        query = query.where(ResourceModel.resource_type == resource_type)
    if region:
        query = query.where(ResourceModel.region == region)
        
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    resources = result.scalars().all()
    return resources

@router.get("/compute", response_model=List[ResourceSchema])
async def get_compute_resources(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve all compute (EC2) resources.
    """
    query = select(ResourceModel).where(ResourceModel.resource_type == "ec2").offset(skip).limit(limit)
    result = await db.execute(query)
    resources = result.scalars().all()
    return resources

@router.get("/databases", response_model=List[ResourceSchema])
async def get_database_resources(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve all database (RDS) resources.
    """
    query = select(ResourceModel).where(ResourceModel.resource_type == "rds").offset(skip).limit(limit)
    result = await db.execute(query)
    resources = result.scalars().all()
    return resources
