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
