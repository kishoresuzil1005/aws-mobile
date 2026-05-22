from app.services.aws.client import get_boto3_client

def discover_rds_instances(region: str = None):
    """
    Fetches all RDS DB instances in the given region.
    """
    client = get_boto3_client('rds', region)
    instances_data = []
    
    try:
        paginator = client.get_paginator('describe_db_instances')
        for page in paginator.paginate():
            for db in page['DBInstances']:
                instances_data.append({
                    "provider_resource_id": db['DBInstanceIdentifier'],
                    "resource_type": "rds",
                    "name": db['DBInstanceIdentifier'],
                    "region": client.meta.region_name,
                    "status": db['DBInstanceStatus'],
                    "tags": db.get('TagList', [])
                })
        return instances_data
    except Exception as e:
        print(f"Error describing RDS instances: {e}")
        return []
