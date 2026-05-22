from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api import deps
from app.models.automation_action import AutomationAction as ActionModel, ActionStatus
from app.schemas.automation import AutomationAction as ActionSchema, AutomationActionCreate
from app.worker.tasks import execute_self_healing_task
from app.services.aws.remediation import rollback_deployment
from app.api.endpoints.ws import manager
from pydantic import UUID4

router = APIRouter()

@router.get("/actions", response_model=List[ActionSchema])
async def get_automation_actions(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve history of all automation actions.
    """
    query = select(ActionModel).order_by(ActionModel.id.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    actions = result.scalars().all()
    return actions

@router.post("/execute", response_model=ActionSchema)
async def execute_action(
    action_in: AutomationActionCreate,
    db: AsyncSession = Depends(deps.get_db),
):
    """
    Manually trigger a self-healing action on a resource.
    """
    # 1. Create record
    new_action = ActionModel(
        name=action_in.name,
        action_type=action_in.action_type,
        resource_id=action_in.resource_id,
        status=ActionStatus.PENDING
    )
    db.add(new_action)
    await db.commit()
    await db.refresh(new_action)
    
    # 2. Trigger async task
    execute_self_healing_task.delay(str(new_action.id))
    
    
    return new_action

@router.post("/rollback/{resource_id}")
async def rollback_action(resource_id: str):
    """
    Simulates rolling back a deployment via ctrl+z logic.
    """
    try:
        success, message = rollback_deployment(resource_id)
        if success:
            await manager.broadcast({
                "type": "ROLLBACK_SUCCESS",
                "message": f"Rollback successful for {resource_id}. Application is healthy (Status 200).",
                "data": {"resource_id": resource_id}
            })
            return {"status": "success", "message": message}
        else:
            raise HTTPException(status_code=500, detail=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
