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
