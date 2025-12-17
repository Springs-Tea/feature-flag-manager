from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import enum


class Environment(str, enum.Enum):
    dev = "dev"
    staging = "staging"
    prod = "prod"


class Flag(Base):
    __tablename__ = "flags"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    rules = relationship("FlagRule", back_populates="flag", cascade="all, delete-orphan")
    audits = relationship("FlagAudit", back_populates="flag", cascade="all, delete-orphan")


class FlagRule(Base):
    __tablename__ = "flag_rules"

    id = Column(Integer, primary_key=True, index=True)
    flag_id = Column(Integer, ForeignKey("flags.id", ondelete="CASCADE"), nullable=False)
    env = Column(Enum(Environment), nullable=False)
    enabled = Column(Boolean, default=False)
    rollout_percent = Column(Integer, default=0)  # 0-100
    allowlist = Column(JSON, default=list)  # List of user IDs
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    flag = relationship("Flag", back_populates="rules")


class FlagAudit(Base):
    __tablename__ = "flag_audits"

    id = Column(Integer, primary_key=True, index=True)
    flag_id = Column(Integer, ForeignKey("flags.id", ondelete="CASCADE"), nullable=False)
    actor_id = Column(String(100), nullable=False)  # User who made the change
    action = Column(String(50), nullable=False)  # create, update, delete
    diff = Column(JSON, nullable=True)  # What changed
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    flag = relationship("Flag", back_populates="audits")
