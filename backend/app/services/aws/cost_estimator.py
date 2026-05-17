import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Static pricing dictionary for demonstration (mocking AWS Pricing API)
EC2_PRICING_MOCK = {
    "t3.micro": 7.50,
    "t3.small": 15.00,
    "t3.medium": 30.00,
    "t3.large": 60.00,
    "m5.large": 70.00,
    "c5.large": 62.00,
    "r5.large": 90.00,
}

RDS_PRICING_MOCK = {
    "db.t3.micro": 15.00,
    "db.t3.medium": 60.00,
    "db.m5.large": 130.00,
}

def estimate_monthly_cost(resource_type: str, specs: Dict[str, Any]) -> float:
    """
    Estimates the monthly cost of a resource before provisioning.
    In a production system, this would query the AWS Pricing API dynamically.
    """
    logger.info(f"Estimating cost for {resource_type} with specs {specs}")
    
    if resource_type.lower() == "ec2":
        instance_type = specs.get("instance_type", "t3.micro")
        return EC2_PRICING_MOCK.get(instance_type, 100.00)
        
    elif resource_type.lower() == "rds":
        instance_type = specs.get("instance_type", "db.t3.micro")
        return RDS_PRICING_MOCK.get(instance_type, 200.00)
        
    elif resource_type.lower() == "s3":
        storage_gb = specs.get("storage_gb", 100)
        # Mock $0.023 per GB
        return storage_gb * 0.023
        
    logger.warning(f"Unknown resource type for estimation: {resource_type}")
    return 50.00 # Default fallback
