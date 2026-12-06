from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, JSON, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from .base import Base

class Audit(Base):
    __tablename__="audits"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    call_id: Mapped[str]=mapped_column(String(128),unique=True,index=True)
    agent_id: Mapped[str]=mapped_column(String(128),index=True)
    customer_id: Mapped[str]=mapped_column(String(128))
    timestamp: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    duration_seconds: Mapped[int]=mapped_column(Integer)
    messages: Mapped[list]=mapped_column(JSON)
    metadata_json: Mapped[dict]=mapped_column(JSON)
    violations: Mapped[list]=mapped_column(JSON)
    risk_score: Mapped[int]=mapped_column(Integer,index=True)
    risk_category: Mapped[str]=mapped_column(String(32),index=True)
    invariant_results: Mapped[list]=mapped_column(JSON)
    processing_ms: Mapped[float]=mapped_column(Float,default=0)
    analyzed_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),index=True)

class EvaluationLabel(Base):
    __tablename__="evaluation_labels"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    call_id: Mapped[str]=mapped_column(String(128),index=True)
    expected_violations: Mapped[list]=mapped_column(JSON)

class ViolationRecord(Base):
    __tablename__="violations"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    violation_id: Mapped[str]=mapped_column(String(256),unique=True,index=True)
    call_id: Mapped[str]=mapped_column(ForeignKey("audits.call_id"),index=True)
    policy_category: Mapped[str]=mapped_column(String(64),index=True)
    severity: Mapped[str]=mapped_column(String(16),index=True)
    flagged_text: Mapped[str]=mapped_column(Text)
    explanation: Mapped[str]=mapped_column(Text)
    detection_rule_id: Mapped[str]=mapped_column(String(128),index=True)
    recommended_action: Mapped[str]=mapped_column(Text)
    message_index: Mapped[int|None]=mapped_column(Integer,nullable=True)
