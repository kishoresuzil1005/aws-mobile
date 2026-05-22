import logging
from sqlalchemy import func
from datetime import datetime, timedelta
from app.models.cloud_account import CloudAccount
from app.models.cost_report import CostReport
from app.models.resource import Resource
from app.models.alert import Alert, AlertStatus
from app.models.incident import Incident, IncidentStatus, IncidentSeverity
from app.services.aws.remediation import stop_ec2_instance

logger = logging.getLogger(__name__)

def evaluate_budgets(db):
    """
    Evaluates current month's spending against cloud account budgets.
    Triggers alerts at 80%, and executes the kill switch at 100%.
    """
    logger.info("Evaluating cloud account budgets...")
    
    accounts = db.query(CloudAccount).filter(CloudAccount.monthly_budget_limit.isnot(None)).all()
    
    # Calculate the start of the current month
    now = datetime.utcnow()
    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    for account in accounts:
        # Sum total cost for this month
        total_spent = db.query(func.sum(CostReport.total_cost)).filter(
            CostReport.cloud_account_id == account.id,
            CostReport.billing_period_start >= start_of_month
        ).scalar() or 0.0
        
        limit = float(account.monthly_budget_limit)
        spent = float(total_spent)
        percentage = (spent / limit) * 100 if limit > 0 else 0
        
        logger.info(f"Account {account.id} spent ${spent} / ${limit} ({percentage:.2f}%)")
        
        if percentage >= 100.0:
            logger.warning(f"CRITICAL: Account {account.id} breached budget limit! Executing Kill Switch.")
            
            # Create a critical incident
            incident = db.query(Incident).filter(
                Incident.title.like(f"%Budget Breach: {account.name}%"),
                Incident.status == IncidentStatus.OPEN
            ).first()
            
            if not incident:
                incident = Incident(
                    title=f"Budget Breach: {account.name}",
                    description=f"Account exceeded monthly budget of ${limit}. Spent: ${spent}. Initiating Kill Switch.",
                    status=IncidentStatus.OPEN,
                    severity=IncidentSeverity.CRITICAL
                )
                db.add(incident)
                db.flush()
                
            # Execute Kill Switch
            execute_account_kill_switch(account.id, db)
            
        elif percentage >= 80.0:
            logger.info(f"Account {account.id} is approaching budget limit.")
            # Trigger an Alert but do not shutdown
            alert_name = f"Budget Warning: {account.name} at {percentage:.1f}%"
            existing_alert = db.query(Alert).filter(
                Alert.name == alert_name,
                Alert.status == AlertStatus.ACTIVE
            ).first()
            
            if not existing_alert:
                alert = Alert(
                    name=alert_name,
                    condition="Budget > 80%",
                    status=AlertStatus.ACTIVE
                )
                db.add(alert)
                
    db.commit()

def execute_account_kill_switch(account_id: str, db):
    """
    Stops all non-essential compute resources in the account to halt billing immediately.
    """
    logger.warning(f"Executing Kill Switch for account {account_id}")
    
    # In a real scenario, you would filter by tags like 'Environment=Dev' or 'Essential=False'
    # Here, we will stop all running EC2 instances as an aggressive protective measure.
    compute_resources = db.query(Resource).filter(
        Resource.cloud_account_id == account_id,
        Resource.resource_type == "ec2",
        Resource.status == "running"
    ).all()
    
    for res in compute_resources:
        logger.info(f"Kill Switch: Stopping instance {res.provider_resource_id}")
        success, message = stop_ec2_instance(res.provider_resource_id, region=res.region)
        if success:
            res.status = "stopped"
        else:
            logger.error(f"Kill Switch Failed for {res.provider_resource_id}: {message}")
            
    db.commit()
