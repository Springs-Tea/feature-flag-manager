import hashlib
from typing import Optional, List
from sqlalchemy.orm import Session
from models import Flag, FlagRule, FlagAudit, Environment
from schemas import FlagCreate, FlagRuleUpdate
from cache import invalidate_flags_cache


def create_flag(db: Session, flag_data: FlagCreate, actor_id: str) -> Flag:
    """Create a new flag with default rules for all environments."""
    flag = Flag(key=flag_data.key, description=flag_data.description)
    db.add(flag)
    db.flush()

    # Create default rules for all environments
    for env in Environment:
        rule = FlagRule(flag_id=flag.id, env=env, enabled=False, rollout_percent=0, allowlist=[])
        db.add(rule)

    # Create audit log
    audit = FlagAudit(
        flag_id=flag.id,
        actor_id=actor_id,
        action="create",
        diff={"key": flag_data.key, "description": flag_data.description}
    )
    db.add(audit)
    db.commit()
    db.refresh(flag)

    invalidate_flags_cache()
    return flag


def get_flag_by_key(db: Session, key: str) -> Optional[Flag]:
    """Get a flag by its key."""
    return db.query(Flag).filter(Flag.key == key).first()


def get_flags(db: Session, env: Optional[str] = None) -> List[Flag]:
    """Get all flags, optionally filtered by environment."""
    query = db.query(Flag)
    if env:
        query = query.join(FlagRule).filter(FlagRule.env == env)
    return query.all()


def update_flag_rule(
    db: Session,
    flag_key: str,
    env: str,
    rule_data: FlagRuleUpdate,
    actor_id: str
) -> Optional[FlagRule]:
    """Update a flag rule for specific environment."""
    flag = get_flag_by_key(db, flag_key)
    if not flag:
        return None

    rule = db.query(FlagRule).filter(
        FlagRule.flag_id == flag.id,
        FlagRule.env == env
    ).first()

    if not rule:
        return None

    # Build diff for audit
    diff = {"env": env, "changes": {}}

    if rule_data.enabled is not None and rule_data.enabled != rule.enabled:
        diff["changes"]["enabled"] = {"old": rule.enabled, "new": rule_data.enabled}
        rule.enabled = rule_data.enabled

    if rule_data.rollout_percent is not None and rule_data.rollout_percent != rule.rollout_percent:
        diff["changes"]["rollout_percent"] = {"old": rule.rollout_percent, "new": rule_data.rollout_percent}
        rule.rollout_percent = rule_data.rollout_percent

    if rule_data.allowlist is not None and rule_data.allowlist != rule.allowlist:
        diff["changes"]["allowlist"] = {"old": rule.allowlist, "new": rule_data.allowlist}
        rule.allowlist = rule_data.allowlist

    # Create audit log if there are changes
    if diff["changes"]:
        audit = FlagAudit(
            flag_id=flag.id,
            actor_id=actor_id,
            action="update",
            diff=diff
        )
        db.add(audit)

    db.commit()
    db.refresh(rule)

    invalidate_flags_cache(env)
    return rule


def delete_flag(db: Session, flag_key: str, actor_id: str) -> bool:
    """Delete a flag and all its rules."""
    flag = get_flag_by_key(db, flag_key)
    if not flag:
        return False

    # Create audit log before deletion
    audit = FlagAudit(
        flag_id=flag.id,
        actor_id=actor_id,
        action="delete",
        diff={"key": flag_key}
    )
    db.add(audit)

    db.delete(flag)
    db.commit()

    invalidate_flags_cache()
    return True


def get_flag_audits(db: Session, flag_key: str) -> List[FlagAudit]:
    """Get audit logs for a specific flag."""
    flag = get_flag_by_key(db, flag_key)
    if not flag:
        return []
    return db.query(FlagAudit).filter(FlagAudit.flag_id == flag.id).order_by(FlagAudit.created_at.desc()).all()


def evaluate_flag(
    flag_key: str,
    env: str,
    user_id: Optional[str],
    db: Session
) -> bool:
    """
    Evaluate if a flag is enabled for a specific user.

    Logic:
    1. If flag is disabled, return False
    2. If user_id is in allowlist, return True
    3. If rollout_percent is 100, return True
    4. If rollout_percent is 0, return False
    5. Otherwise, use consistent hashing to determine if user is in rollout
    """
    flag = get_flag_by_key(db, flag_key)
    if not flag:
        return False

    rule = next((r for r in flag.rules if r.env.value == env), None)
    if not rule:
        return False

    # Check if globally disabled
    if not rule.enabled:
        return False

    # Check allowlist
    if user_id and rule.allowlist and user_id in rule.allowlist:
        return True

    # Check rollout percentage
    if rule.rollout_percent >= 100:
        return True

    if rule.rollout_percent <= 0:
        return False

    # Consistent hashing for rollout
    if user_id:
        hash_key = f"{flag_key}:{user_id}"
        hash_value = int(hashlib.md5(hash_key.encode()).hexdigest(), 16)
        bucket = hash_value % 100
        return bucket < rule.rollout_percent

    return False
