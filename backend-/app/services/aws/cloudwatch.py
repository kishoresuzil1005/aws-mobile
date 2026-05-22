from datetime import datetime, timedelta
from app.services.aws.client import get_boto3_client

def get_metric_data(
    resource_id: str, 
    metric_name: str, 
    namespace: str = 'AWS/EC2', 
    dimension_name: str = 'InstanceId',
    region: str = None, 
    hours: int = 1
):
    """
    Generic function to fetch any CloudWatch metric.
    """
    client = get_boto3_client('cloudwatch', region)
    
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    try:
        response = client.get_metric_statistics(
            Namespace=namespace,
            MetricName=metric_name,
            Dimensions=[
                {
                    'Name': dimension_name,
                    'Value': resource_id
                },
            ],
            StartTime=start_time,
            EndTime=end_time,
            Period=300, # 5 minute intervals
            Statistics=['Average']
        )
        
        datapoints = response.get('Datapoints', [])
        # Sort by timestamp
        datapoints.sort(key=lambda x: x['Timestamp'])
        
        return [
            {
                "timestamp": dp['Timestamp'],
                "value": dp['Average'],
                "unit": dp['Unit']
            } for dp in datapoints
        ]
    except Exception as e:
        print(f"Error fetching CloudWatch metric {metric_name} for {resource_id}: {e}")
        return []

def get_cpu_metrics(instance_id: str, region: str = None, hours: int = 1):
    return get_metric_data(instance_id, 'CPUUtilization', region=region, hours=hours)

def get_network_in_metrics(instance_id: str, region: str = None, hours: int = 1):
    return get_metric_data(instance_id, 'NetworkIn', region=region, hours=hours)

def get_network_out_metrics(instance_id: str, region: str = None, hours: int = 1):
    return get_metric_data(instance_id, 'NetworkOut', region=region, hours=hours)

def get_memory_metrics(instance_id: str, region: str = None, hours: int = 1):
    # Typically requires CloudWatch Agent (CWAgent namespace)
    return get_metric_data(instance_id, 'MemoryUtilization', namespace='CWAgent', region=region, hours=hours)

def get_restart_metrics(resource_id: str, region: str = None, hours: int = 1):
    # Mocking a restart count metric
    return get_metric_data(resource_id, 'RestartCount', namespace='Custom/Operations', dimension_name='ResourceId', region=region, hours=hours)

def get_failed_deployment_metrics(resource_id: str, region: str = None, hours: int = 1):
    # Mocking a failed deployments metric
    return get_metric_data(resource_id, 'FailedDeployments', namespace='Custom/Operations', dimension_name='ResourceId', region=region, hours=hours)
