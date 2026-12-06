import re
from typing import Any
from pydantic import BaseModel, Field, ConfigDict, field_validator
from .calls import Category, Severity

class PolicyRule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rule_id: str = Field(min_length=1, max_length=100)
    category: Category
    severity: Severity
    enabled: bool = True
    pattern: str = Field(max_length=1_000)
    explanation: str = Field(min_length=1, max_length=1_000)
    action: str = Field(min_length=1, max_length=1_000)

    @field_validator("pattern")
    @classmethod
    def valid_regex(cls, value):
        try: re.compile(value)
        except re.error as exc: raise ValueError(f"Invalid policy regular expression: {exc}")
        return value

class PolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scoring: dict[str, Any]
    rules: list[PolicyRule]

    @field_validator("rules")
    @classmethod
    def unique_rules(cls, value):
        ids=[rule.rule_id for rule in value]
        if len(ids)!=len(set(ids)): raise ValueError("rule_id values must be unique")
        return value
