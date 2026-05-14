from typing import Optional
from uuid import UUID
from pydantic import BaseModel

class TeamBase(BaseModel):
    name: str
    description: Optional[str] = None

class TeamCreate(TeamBase):
    pass

class TeamUpdate(TeamBase):
    pass

class Team(TeamBase):
    id: UUID

    model_config = {"from_attributes": True}
