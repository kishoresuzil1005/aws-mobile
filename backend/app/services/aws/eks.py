from app.services.aws.client import get_boto3_client

def discover_eks_clusters(region: str = None):
    """
    Fetches all EKS clusters in the given region.
    """
    client = get_boto3_client('eks', region)
    clusters_data = []
    
    try:
        paginator = client.get_paginator('list_clusters')
        for page in paginator.paginate():
            for cluster_name in page['clusters']:
                # Need a secondary call to get status
                desc = client.describe_cluster(name=cluster_name)['cluster']
                clusters_data.append({
                    "provider_resource_id": cluster_name,
                    "resource_type": "eks",
                    "name": cluster_name,
                    "region": client.meta.region_name,
                    "status": desc['status'].lower(),
                    "tags": [{"Key": k, "Value": v} for k, v in desc.get('tags', {}).items()]
                })
        return clusters_data
    except Exception as e:
        print(f"Error describing EKS clusters: {e}")
        return []
