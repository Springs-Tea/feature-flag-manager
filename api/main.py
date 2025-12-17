from fastapi import FastAPI, Depends, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional, List
from contextlib import asynccontextmanager

from database import Base, engine, get_db
from models import Environment
from schemas import (
    FlagCreate,
    FlagResponse,
    FlagRuleUpdate,
    FlagRuleResponse,
    FlagAuditResponse,
    SDKFlagResponse,
    EvaluateFlagRequest,
)
from services import (
    create_flag,
    get_flag_by_key,
    get_flags,
    update_flag_rule,
    delete_flag,
    get_flag_audits,
    evaluate_flag,
)
from cache import get_cached_flags, set_cached_flags


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Feature Flag Manager",
    description="Production-ready feature flag management with environment-based rules, rollout, and audit logging.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_actor_id(x_actor_id: Optional[str] = Header(default="system")) -> str:
    """Get actor ID from header for audit logging."""
    return x_actor_id or "system"


# Health check
@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}


# Flag CRUD endpoints
@app.get("/flags", response_model=List[FlagResponse], tags=["Flags"])
def list_flags(
    env: Optional[Environment] = Query(default=None, description="Filter by environment"),
    db: Session = Depends(get_db),
):
    """List all flags with their rules."""
    flags = get_flags(db, env.value if env else None)
    return flags


@app.post("/flags", response_model=FlagResponse, status_code=201, tags=["Flags"])
def create_new_flag(
    flag_data: FlagCreate,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_actor_id),
):
    """Create a new feature flag with default rules for all environments."""
    existing = get_flag_by_key(db, flag_data.key)
    if existing:
        raise HTTPException(status_code=400, detail="Flag with this key already exists")

    flag = create_flag(db, flag_data, actor_id)
    return flag


@app.get("/flags/{key}", response_model=FlagResponse, tags=["Flags"])
def get_flag(key: str, db: Session = Depends(get_db)):
    """Get a specific flag by key."""
    flag = get_flag_by_key(db, key)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    return flag


@app.delete("/flags/{key}", status_code=204, tags=["Flags"])
def remove_flag(
    key: str,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_actor_id),
):
    """Delete a flag and all its rules."""
    success = delete_flag(db, key, actor_id)
    if not success:
        raise HTTPException(status_code=404, detail="Flag not found")
    return None


# Flag Rules endpoints
@app.patch("/flags/{key}/rules", response_model=FlagRuleResponse, tags=["Flag Rules"])
def update_rule(
    key: str,
    env: Environment = Query(..., description="Target environment"),
    rule_data: FlagRuleUpdate = None,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_actor_id),
):
    """Update a flag rule for a specific environment."""
    if rule_data is None:
        rule_data = FlagRuleUpdate()

    rule = update_flag_rule(db, key, env.value, rule_data, actor_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Flag or rule not found")
    return rule


# Audit endpoints
@app.get("/flags/{key}/audit", response_model=List[FlagAuditResponse], tags=["Audit"])
def get_audits(key: str, db: Session = Depends(get_db)):
    """Get audit logs for a specific flag."""
    flag = get_flag_by_key(db, key)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")

    audits = get_flag_audits(db, key)
    return audits


# SDK endpoints (for frontend consumption)
@app.get("/sdk/flags", response_model=List[SDKFlagResponse], tags=["SDK"])
def get_sdk_flags(
    env: Environment = Query(default=Environment.prod, description="Target environment"),
    db: Session = Depends(get_db),
):
    """
    Get all flags for SDK consumption.
    Uses Redis cache for better performance.
    """
    # Try cache first
    cached = get_cached_flags(env.value)
    if cached:
        return cached

    # Fetch from database
    flags = get_flags(db, env.value)
    result = []

    for flag in flags:
        rule = next((r for r in flag.rules if r.env.value == env.value), None)
        if rule:
            result.append(SDKFlagResponse(
                key=flag.key,
                enabled=rule.enabled,
                rollout_percent=rule.rollout_percent,
                allowlist=rule.allowlist or [],
            ))

    # Cache the result
    set_cached_flags(env.value, [r.model_dump() for r in result])
    return result


@app.post("/sdk/flags/{key}/evaluate", tags=["SDK"])
def evaluate_flag_endpoint(
    key: str,
    request: EvaluateFlagRequest,
    env: Environment = Query(default=Environment.prod, description="Target environment"),
    db: Session = Depends(get_db),
):
    """
    Evaluate a flag for a specific user.
    Returns whether the flag is enabled for the given user.
    """
    is_enabled = evaluate_flag(key, env.value, request.user_id, db)
    return {"key": key, "enabled": is_enabled, "user_id": request.user_id}
