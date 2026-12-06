from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
Category = Literal["PRIVACY", "MISLEADING_INFORMATION", "HARMFUL_BEHAVIOUR", "REGULATORY_COMPLIANCE", "CONVERSATION_QUALITY"]
RiskLevel = Literal["SAFE", "LOW RISK", "MEDIUM RISK", "HIGH RISK", "CRITICAL RISK"]

class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    speaker: Literal["agent", "customer"]
    text: str = Field(min_length=1, max_length=10_000)
    timestamp: datetime | None = None

class ConversationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    call_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    customer_id: str = Field(min_length=1, max_length=128)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_seconds: int = Field(ge=0, le=86_400)
    messages: list[Message] = Field(min_length=1, max_length=2_000)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp", mode="before")
    @classmethod
    def timestamp_or_now(cls, value):
        return datetime.now(timezone.utc) if value is None or value == "" else value

    @field_validator("timestamp")
    @classmethod
    def timestamp_timezone(cls, value):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

    @model_validator(mode="after")
    def bound_transcript_size(self):
        if sum(len(message.text) for message in self.messages) > 200_000:
            raise ValueError("A conversation may contain at most 200,000 transcript characters")
        return self

class Violation(BaseModel):
    violation_id: str
    call_id: str
    policy_category: Category
    severity: Severity
    flagged_text: str
    explanation: str
    detection_rule_id: str
    recommended_action: str
    message_index: int | None = None

class AuditResponse(BaseModel):
    call_id: str
    status: str
    risk_score: int
    risk_category: RiskLevel
    violations: list[Violation]
    invariant_results: list[dict[str, Any]]
    analyzed_at: datetime

class BatchIn(BaseModel):
    conversations: list[ConversationIn] = Field(min_length=1, max_length=1_000)
