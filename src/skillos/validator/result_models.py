from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, Field  # Fix 1: Field was missing


class Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"


class GateResult(BaseModel):
    gate_name: str
    status: Status
    reason: Optional[str] = None
    details: List[str] = Field(default_factory=list)


class ValidationResult(BaseModel):
    overall: Status
    gates: List[GateResult]
    skill_id: Optional[str] = None
    version: Optional[str] = None
