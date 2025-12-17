from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class Environment(str, Enum):
    dev = "dev"
    staging = "staging"
    prod = "prod"


# Flag Schemas
class FlagCreate(BaseModel):
    key: str = Field(..., min_length=1, max_length=100, pattern="^[a-zA-Z][a-zA-Z0-9_-]*$")
    description: Optional[str] = None


class FlagUpdate(BaseModel):
    description: Optional[str] = None


class FlagRuleCreate(BaseModel):
    env: Environment
    enabled: bool = False
    rollout_percent: int = Field(default=0, ge=0, le=100)
    allowlist: List[str] = Field(default_factory=list)


class FlagRuleUpdate(BaseModel):
    enabled: Optional[bool] = None
    rollout_percent: Optional[int] = Field(default=None, ge=0, le=100)
    allowlist: Optional[List[str]] = None


class FlagRuleResponse(BaseModel):
    id: int
    env: Environment
    enabled: bool
    rollout_percent: int
    allowlist: List[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FlagResponse(BaseModel):
    id: int
    key: str
    description: Optional[str]
    rules: List[FlagRuleResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FlagListResponse(BaseModel):
    id: int
    key: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Audit Schemas
class FlagAuditResponse(BaseModel):
    id: int
    actor_id: str
    action: str
    diff: Optional[dict]
    created_at: datetime

    class Config:
        from_attributes = True


# SDK Response (for frontend consumption)
class SDKFlagResponse(BaseModel):
    key: str
    enabled: bool
    rollout_percent: int
    allowlist: List[str]


class EvaluateFlagRequest(BaseModel):
    user_id: Optional[str] = None
