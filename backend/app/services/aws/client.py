import boto3
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

def get_boto3_client(service_name: str, region_name: str = None):
    """
    Initializes a boto3 client for a given service.
    For the MVP, this relies on the environment variables 
    (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY) injected into the container.
    """
    region = region_name or settings.AWS_REGION
    
    try:
        client = boto3.client(
            service_name,
            region_name=region
        )
        return client
    except Exception as e:
        logger.error(f"Failed to initialize boto3 client for {service_name}: {e}")
        raise
