from app.services.aws.client import get_boto3_client

def discover_ec2_instances(region: str = None):
    """
    Fetches all EC2 instances in the given region.
    Returns a list of dictionaries with instance metadata.
    """
    client = get_boto3_client('ec2', region)
    instances_data = []
    
    try:
        paginator = client.get_paginator('describe_instances')
        for page in paginator.paginate():
            for reservation in page['Reservations']:
                for instance in reservation['Instances']:
                    name = "Unknown"
                    tags = instance.get('Tags', [])
                    for tag in tags:
                        if tag['Key'] == 'Name':
                            name = tag['Value']
                            break
                            
                    instances_data.append({
                        "provider_resource_id": instance['InstanceId'],
                        "resource_type": "ec2",
                        "name": name,
                        "region": client.meta.region_name,
                        "status": instance['State']['Name'],
                        "tags": tags
                    })
        return instances_data
    except Exception as e:
        print(f"Error describing EC2 instances: {e}")
        return []

def provision_ec2_instance(name: str, instance_type: str = "t2.micro", ami_id: str = "ami-0c55b159cbfafe1f0", region: str = "us-east-1"):
    """
    Provisions a new EC2 instance with the specified name and instance type.
    Defaults to an Amazon Linux 2 AMI in us-east-1 if ami_id is not provided.
    """
    client = get_boto3_client('ec2', region)
    try:
        response = client.run_instances(
            ImageId=ami_id,
            InstanceType=instance_type,
            MinCount=1,
            MaxCount=1,
            TagSpecifications=[
                {
                    'ResourceType': 'instance',
                    'Tags': [
                        {
                            'Key': 'Name',
                            'Value': name
                        },
                    ]
                },
            ]
        )
        instance = response['Instances'][0]
        return {
            "provider_resource_id": instance['InstanceId'],
            "resource_type": "ec2",
            "name": name,
            "region": region,
            "status": instance['State']['Name'],
            "tags": instance.get('Tags', [])
        }
    except Exception as e:
        print(f"Error provisioning EC2 instance: {e}")
        raise e

def start_ec2_instance(instance_id: str, region: str = "us-east-1"):
    client = get_boto3_client('ec2', region)
    try:
        response = client.start_instances(InstanceIds=[instance_id])
        return response
    except Exception as e:
        print(f"Error starting EC2 instance {instance_id}: {e}")
        raise e

def stop_ec2_instance(instance_id: str, region: str = "us-east-1"):
    client = get_boto3_client('ec2', region)
    try:
        response = client.stop_instances(InstanceIds=[instance_id])
        return response
    except Exception as e:
        print(f"Error stopping EC2 instance {instance_id}: {e}")
        raise e

def terminate_ec2_instance(instance_id: str, region: str = "us-east-1"):
    client = get_boto3_client('ec2', region)
    try:
        response = client.terminate_instances(InstanceIds=[instance_id])
        return response
    except Exception as e:
        print(f"Error terminating EC2 instance {instance_id}: {e}")
        raise e

