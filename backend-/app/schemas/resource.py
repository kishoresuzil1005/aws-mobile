from typing import List, Optional, Dict, Any
from pydantic import BaseModel, UUID4
from datetime import datetime

class ResourceBase(BaseModel):
    provider_resource_id: str
    resource_type: str
    name: Optional[str] = None
    region: str
    status: str
    tags: Optional[List[Dict[str, Any]]] = None

class ResourceCreate(ResourceBase):
    cloud_account_id: UUID4

class ResourceUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    tags: Optional[List[Dict[str, Any]]] = None

class Resource(ResourceBase):
    id: UUID4
    cloud_account_id: UUID4
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ProvisionRequest(BaseModel):
    name: str
    instance_type: str = "t2.micro"
    ami_id: str = "ami-0c55b159cbfafe1f0"
    region: str = "us-east-1"
