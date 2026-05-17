import time
from datetime import datetime
from sqlalchemy import func
from app.core.celery_app import celery_app
from app.db.session import SessionLocalSync
from app.models.cloud_account import CloudAccount, ProviderEnum
from app.models.resource import Resource
from app.models.team import Team
from app.models.metric import Metric
from app.services.aws.ec2 import discover_ec2_instances
from app.services.aws.rds import discover_rds_instances
from app.services.aws.s3 import discover_s3_buckets
from app.services.aws.eks import discover_eks_clusters
from app.services.aws.cloudwatch import (
    get_cpu_metrics, get_network_in_metrics, get_network_out_metrics, get_metric_data,
    get_memory_metrics, get_restart_metrics, get_failed_deployment_metrics
)
from app.services.aws.cost_explorer import get_daily_costs

def get_or_create_default_aws_account(db):
    """
    Ensures a default team and AWS cloud account exist for MVP purposes.
    """
    # 1. Get or Create Team
    team = db.query(Team).first()
    if not team:
        team = Team(name="Default Team")
        db.add(team)
        db.flush()
    
    # 2. Get or Create AWS Account
    account = db.query(CloudAccount).filter(CloudAccount.provider == ProviderEnum.AWS).first()
    if not account:
        account = CloudAccount(
            team_id=team.id,
            provider=ProviderEnum.AWS,
            account_id="aws-mvp-account",
            name="Primary AWS Account",
            credentials_encrypted="env", # Using env vars for now
            status="active"
        )
        db.add(account)
        db.flush()
    
    return account

@celery_app.task(name="app.worker.tasks.collect_metrics_task")
def collect_metrics_task():
    """
    Scheduled task to pull inventory and metrics from all connected cloud accounts.
    """
    print("Executing collect_metrics_task: Fetching infrastructure state and metrics...")
    db = SessionLocalSync()
    
    try:
        account = get_or_create_default_aws_account(db)
        
        # 1. Discover Resources
        discovered = []
        discovered.extend(discover_ec2_instances())
        discovered.extend(discover_rds_instances())
        discovered.extend(discover_s3_buckets())
        discovered.extend(discover_eks_clusters())
        
        print(f"Discovered total {len(discovered)} resources.")
        
        # 2. Upsert Resources to DB
        for item in discovered:
            resource = db.query(Resource).filter(
                Resource.provider_resource_id == item['provider_resource_id']
            ).first()
            
            if not resource:
                resource = Resource(
                    cloud_account_id=account.id,
                    provider_resource_id=item['provider_resource_id'],
                    resource_type=item['resource_type'],
                    name=item['name'],
                    region=item['region'],
                    status=item['status'],
                    tags=item['tags']
                )
                db.add(resource)
            else:
                resource.name = item['name']
                resource.status = item['status']
                resource.tags = item['tags']
                resource.updated_at = func.now()
        
        db.commit() # Commit resources first so we can link metrics
        
        # 3. Collect Metrics for Compute Resources
        compute_resources = db.query(Resource).filter(Resource.resource_type == "ec2").all()
        for res in compute_resources:
            print(f"Collecting metrics for resource: {res.provider_resource_id}")
            
            # List of metrics to fetch
            metrics_to_fetch = [
                ("CPUUtilization", get_cpu_metrics),
                ("NetworkIn", get_network_in_metrics),
                ("NetworkOut", get_network_out_metrics),
                ("MemoryUtilization", get_memory_metrics),
                ("RestartCount", get_restart_metrics),
                ("FailedDeployments", get_failed_deployment_metrics),
            ]
            
            for metric_name, fetch_func in metrics_to_fetch:
                data = fetch_func(res.provider_resource_id, region=res.region, hours=1)
                for dp in data:
                    exists = db.query(Metric).filter(
                        Metric.resource_id == res.id,
                        Metric.metric_name == metric_name,
                        Metric.timestamp == dp['timestamp']
                    ).first()
                    if not exists:
                        db.add(Metric(
                            resource_id=res.id,
                            metric_name=metric_name,
                            value=dp['value'],
                            timestamp=dp['timestamp']
                        ))

            # Fetch StatusCheckFailed (Health check)
            health_data = get_metric_data(res.provider_resource_id, "StatusCheckFailed", region=res.region, hours=1)
            for dp in health_data:
                exists = db.query(Metric).filter(
                    Metric.resource_id == res.id,
                    Metric.metric_name == "StatusCheckFailed",
                    Metric.timestamp == dp['timestamp']
                ).first()
                if not exists:
                    db.add(Metric(
                        resource_id=res.id,
                        metric_name="StatusCheckFailed",
                        value=dp['value'],
                        timestamp=dp['timestamp']
                    ))

        db.commit()
        print("Metrics collection complete!")
        
    except Exception as e:
        db.rollback()
        print(f"Error in collect_metrics_task: {e}")
        raise e
    finally:
        db.close()
        
    return "success"

from app.models.incident import Incident, IncidentStatus, IncidentSeverity

@celery_app.task(name="app.worker.tasks.scan_incidents_task")
def scan_incidents_task():
    """
    Scheduled task to detect anomalies and open incidents based on collected metrics.
    """
    print("Executing scan_incidents_task: Scanning for anomalies...")
    db = SessionLocalSync()
    
    try:
        # 1. Fetch Compute Resources
        compute_resources = db.query(Resource).filter(Resource.resource_type == "ec2").all()
        
        for res in compute_resources:
            # Define rules: (MetricName, Threshold, Condition, IncidentTitle, Severity, DescriptionTemplate)
            rules = [
                ("CPUUtilization", 90, "gt", "High CPU Utilization", IncidentSeverity.HIGH, "CPU utilization is at {value:.2f}%, exceeding the 90% threshold."),
                ("MemoryUtilization", 90, "gt", "High Memory Utilization", IncidentSeverity.HIGH, "Memory utilization is at {value:.2f}%, exceeding the 90% threshold."),
                ("StatusCheckFailed", 0, "gt", "Service Unavailable", IncidentSeverity.CRITICAL, "AWS Status Check reported a failure (StatusCheckFailed > 0)."),
                ("RestartCount", 5, "gt", "Restart Loops Detected", IncidentSeverity.HIGH, "Resource has restarted {value} times, exceeding threshold of 5."),
                ("FailedDeployments", 0, "gt", "Failed Deployments Detected", IncidentSeverity.HIGH, "Resource experienced {value} failed deployments."),
            ]

            for metric_name, threshold, condition, title_prefix, severity, desc_template in rules:
                latest_metric = db.query(Metric).filter(
                    Metric.resource_id == res.id,
                    Metric.metric_name == metric_name
                ).order_by(Metric.timestamp.desc()).first()

                if latest_metric:
                    triggered = False
                    if condition == "gt" and latest_metric.value > threshold:
                        triggered = True

                    if triggered:
                        # Check for existing open incident
                        existing = db.query(Incident).filter(
                            Incident.resource_id == res.id,
                            Incident.status == IncidentStatus.OPEN,
                            Incident.title.like(f"%{title_prefix}%")
                        ).first()

                        if not existing:
                            db.add(Incident(
                                title=f"{title_prefix}: {res.name or res.provider_resource_id}",
                                description=desc_template.format(value=latest_metric.value),
                                status=IncidentStatus.OPEN,
                                severity=severity,
                                resource_id=res.id
                            ))
        
        db.commit()
        print("scan_incidents_task complete!")
        
    except Exception as e:
        db.rollback()
        print(f"Error in scan_incidents_task: {e}")
        raise e
    finally:
        db.close()
        
    return "success"

from app.models.cost_report import CostReport

@celery_app.task(name="app.worker.tasks.calculate_costs_task")
def calculate_costs_task():
    """
    Scheduled nightly task to aggregate billing data and update CostReports.
    """
    print("Executing calculate_costs_task: Aggregating billing data from AWS Cost Explorer...")
    db = SessionLocalSync()
    
    try:
        account = get_or_create_default_aws_account(db)
        
        # 1. Fetch Costs from AWS (Last 30 days)
        costs = get_daily_costs(days=30)
        
        if not costs:
            print("No billing data fetched (Ensure Cost Explorer is enabled in AWS account).")
            return "no_data"
            
        # 2. Persist to DB
        for entry in costs:
            start_dt = datetime.fromisoformat(entry['start'])
            end_dt = datetime.fromisoformat(entry['end'])
            
            # Check for existing report for this period
            report = db.query(CostReport).filter(
                CostReport.cloud_account_id == account.id,
                CostReport.billing_period_start == start_dt
            ).first()
            
            if not report:
                report = CostReport(
                    cloud_account_id=account.id,
                    billing_period_start=start_dt,
                    billing_period_end=end_dt,
                    total_cost=entry['total_cost'],
                    currency=entry['currency']
                )
                db.add(report)
            else:
                report.total_cost = entry['total_cost']
                report.billing_period_end = end_dt
                
        db.commit()
        print(f"Cost aggregation complete. Processed {len(costs)} days of data.")
        
    except Exception as e:
        db.rollback()
        print(f"Error in calculate_costs_task: {e}")
        raise e
    finally:
        db.close()
        
    return "success"

from app.services.notifications import dispatch_alert

@celery_app.task(name="app.worker.tasks.deliver_alerts_task")
def deliver_alerts_task(alert_id: str):
    """
    Async task to deliver notifications via Email/Slack/Push when an alert fires.
    """
    print(f"Executing deliver_alerts_task for alert {alert_id}...")
    db = SessionLocalSync()
    try:
        dispatch_alert(alert_id, db)
    except Exception as e:
        print(f"Error in deliver_alerts_task: {e}")
    finally:
        db.close()
    
    print("deliver_alerts_task complete!")
    return "success"

from app.models.automation_action import AutomationAction, ActionStatus
from app.services.aws.remediation import (
    restart_ec2_instance, stop_ec2_instance, start_ec2_instance,
    restart_container, scale_workload, replace_unhealthy_instance, rollback_deployment
)

@celery_app.task(name="app.worker.tasks.execute_self_healing_task")
def execute_self_healing_task(action_id: str):
    """
    Async task to execute automated remediation (e.g. restart EC2 instance).
    """
    print(f"Executing execute_self_healing_task for action {action_id}...")
    db = SessionLocalSync()
    
    try:
        # 1. Fetch Action
        action = db.query(AutomationAction).filter(AutomationAction.id == action_id).first()
        if not action:
            print(f"Action {action_id} not found.")
            return "not_found"
            
        resource = action.resource
        print(f"Executing {action.action_type} on {resource.provider_resource_id}")
        
        success = False
        message = "Unsupported action type"
        
        # 2. Map actions to services
        if action.action_type in ["restart", "restart_instance"]:
            success, message = restart_ec2_instance(resource.provider_resource_id, region=resource.region)
        elif action.action_type in ["stop", "stop_instance"]:
            success, message = stop_ec2_instance(resource.provider_resource_id, region=resource.region)
        elif action.action_type in ["start", "start_instance"]:
            success, message = start_ec2_instance(resource.provider_resource_id, region=resource.region)
        elif action.action_type == "restart_container":
            success, message = restart_container(resource.provider_resource_id, region=resource.region)
        elif action.action_type == "scale_workload":
            success, message = scale_workload(resource.provider_resource_id, region=resource.region)
        elif action.action_type == "replace_instance":
            success, message = replace_unhealthy_instance(resource.provider_resource_id, region=resource.region)
        elif action.action_type == "rollback_deployment":
            success, message = rollback_deployment(resource.provider_resource_id, region=resource.region)
            
        # 3. Update status
        action.status = ActionStatus.SUCCESS if success else ActionStatus.FAILED
        action.executed_at = func.now()
        action.logs = message
        db.commit()
        
        print(f"Action {action.action_type} completed with status: {action.status}")
        
    except Exception as e:
        db.rollback()
        print(f"Error in execute_self_healing_task: {e}")
        raise e
    finally:
        db.close()
        
    return "success"

from app.services.cost_governance import evaluate_budgets

@celery_app.task(name="app.worker.tasks.enforce_cost_governance_task")
def enforce_cost_governance_task():
    """
    Scheduled task to enforce budget limits and execute kill switches if breached.
    """
    print("Executing enforce_cost_governance_task: Checking budgets...")
    db = SessionLocalSync()
    
    try:
        evaluate_budgets(db)
        print("enforce_cost_governance_task complete!")
    except Exception as e:
        db.rollback()
        print(f"Error in enforce_cost_governance_task: {e}")
        raise e
    finally:
        db.close()
        
    return "success"
