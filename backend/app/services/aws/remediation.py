from app.services.aws.client import get_boto3_client

def restart_ec2_instance(instance_id: str, region: str = None):
    """
    Reboots a specific EC2 instance.
    """
    client = get_boto3_client('ec2', region)
    try:
        client.reboot_instances(InstanceIds=[instance_id])
        return True, "Reboot command sent successfully."
    except Exception as e:
        return False, str(e)

def stop_ec2_instance(instance_id: str, region: str = None):
    """
    Stops a specific EC2 instance.
    """
    client = get_boto3_client('ec2', region)
    try:
        client.stop_instances(InstanceIds=[instance_id])
        return True, "Stop command sent successfully."
    except Exception as e:
        return False, str(e)

def start_ec2_instance(instance_id: str, region: str = None):
    """
    Starts a specific EC2 instance.
    """
    client = get_boto3_client('ec2', region)
    try:
        client.start_instances(InstanceIds=[instance_id])
        return True, "Start command sent successfully."
    except Exception as e:
        return False, str(e)

def restart_container(resource_id: str, region: str = None):
    """
    Simulates restarting a container (e.g., via ECS or EKS).
    """
    return True, f"Mock: Container {resource_id} restart command sent successfully."

def scale_workload(resource_id: str, region: str = None, direction: str = "up"):
    """
    Simulates scaling an ASG or ECS service up or down.
    """
    return True, f"Mock: Workload {resource_id} scale {direction} command sent successfully."

def replace_unhealthy_instance(instance_id: str, region: str = None):
    """
    Simulates terminating an unhealthy instance and letting the ASG replace it.
    """
    return True, f"Mock: Instance {instance_id} marked for replacement successfully."

def rollback_deployment(resource_id: str, region: str = None):
    """
    Simulates rolling back a CodeDeploy or EKS deployment to the previous stable version.
    """
    return True, f"Mock: Deployment rollback for {resource_id} initiated successfully."
