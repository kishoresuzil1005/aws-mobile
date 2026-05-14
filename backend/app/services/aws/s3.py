from app.services.aws.client import get_boto3_client

def discover_s3_buckets(region: str = None):
    """
    Fetches all S3 buckets. S3 is global, but the client needs a region.
    """
    client = get_boto3_client('s3', region)
    buckets_data = []
    
    try:
        response = client.list_buckets()
        for bucket in response.get('Buckets', []):
            buckets_data.append({
                "provider_resource_id": bucket['Name'],
                "resource_type": "s3",
                "name": bucket['Name'],
                "region": "global",
                "status": "available",
                "tags": [] # Could fetch tags, but requires separate API call per bucket
            })
        return buckets_data
    except Exception as e:
        print(f"Error describing S3 buckets: {e}")
        return []
