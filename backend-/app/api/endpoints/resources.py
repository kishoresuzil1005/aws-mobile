from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api import deps
from app.models.resource import Resource as ResourceModel
from app.schemas.resource import Resource as ResourceSchema, ProvisionRequest
from app.services.aws.ec2 import provision_ec2_instance, discover_ec2_instances, start_ec2_instance, stop_ec2_instance, terminate_ec2_instance
from app.services.aws.cloudwatch import get_cpu_metrics, get_network_in_metrics, get_network_out_metrics
from app.api.endpoints.ws import manager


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

@router.post("/provision")
async def provision_resource(request: ProvisionRequest):
    """
    Provision a new cloud resource via AWS APIs.
    """
    try:
        instance_data = provision_ec2_instance(
            name=request.name,
            instance_type=request.instance_type,
            ami_id=request.ami_id,
            region=request.region
        )
        
        await manager.broadcast({
            "type": "PROVISION_SUCCESS",
            "message": f"EC2 instance '{request.name}' provisioned successfully.",
            "data": instance_data
        })
        return instance_data
    except Exception as e:
        await manager.broadcast({
            "type": "PROVISION_ERROR",
            "message": f"Failed to provision EC2 instance '{request.name}'.",
            "error": str(e)
        })
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{instance_id}/start")
async def start_resource(instance_id: str, region: str = "us-east-1"):
    try:
        response = start_ec2_instance(instance_id, region)
        await manager.broadcast({
            "type": "RESOURCE_START",
            "message": f"EC2 instance '{instance_id}' is starting.",
            "data": {"instance_id": instance_id}
        })
        return {"status": "starting", "instance_id": instance_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{instance_id}/stop")
async def stop_resource(instance_id: str, region: str = "us-east-1"):
    try:
        response = stop_ec2_instance(instance_id, region)
        await manager.broadcast({
            "type": "RESOURCE_STOP",
            "message": f"EC2 instance '{instance_id}' is stopping.",
            "data": {"instance_id": instance_id}
        })
        return {"status": "stopping", "instance_id": instance_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{instance_id}")
async def delete_resource(instance_id: str, region: str = "us-east-1"):
    try:
        response = terminate_ec2_instance(instance_id, region)
        await manager.broadcast({
            "type": "RESOURCE_TERMINATE",
            "message": f"EC2 instance '{instance_id}' is terminating.",
            "data": {"instance_id": instance_id}
        })
        return {"status": "terminating", "instance_id": instance_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{instance_id}/metrics")
async def get_resource_metrics(instance_id: str, region: str = "us-east-1", hours: int = 1):
    try:
        cpu = get_cpu_metrics(instance_id, region, hours)
        net_in = get_network_in_metrics(instance_id, region, hours)
        net_out = get_network_out_metrics(instance_id, region, hours)
        
        # Taking the latest value for simplicity, or 0 if none
        latest_cpu = cpu[-1]['value'] if cpu else 0.0
        latest_net_in = net_in[-1]['value'] if net_in else 0.0
        latest_net_out = net_out[-1]['value'] if net_out else 0.0
        
        return {
            "instance_id": instance_id,
            "cpu_utilization": latest_cpu,
            "network_in": latest_net_in,
            "network_out": latest_net_out,
            "status": "active"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
