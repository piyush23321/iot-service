from typing import Optional, Literal
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    user_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    status: Literal["active", "inactive"] = "active"


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    status: Optional[Literal["active", "inactive"]] = None


class UserResponse(BaseModel):
    user_id: str
    name: str
    status: str
