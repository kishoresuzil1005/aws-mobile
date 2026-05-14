from fastapi import APIRouter
from app.worker.tasks import collect_metrics_task, scan_incidents_task

router = APIRouter()

@router.post("/trigger-aws-discovery")
async def trigger_aws_discovery():
    """
    Manually triggers the AWS resource discovery and metrics collection task.
    """
    task = collect_metrics_task.delay()
    return {"message": "AWS Discovery task triggered", "task_id": task.id}

@router.post("/trigger-incident-scan")
async def trigger_incident_scan():
    """
    Manually triggers the incident detection engine scan.
    """
    task = scan_incidents_task.delay()
    return {"message": "Incident scan task triggered", "task_id": task.id}
