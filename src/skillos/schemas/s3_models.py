from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class SkillMeta(BaseModel):
    id: str
    version: str
    author: str
    classification: Literal["personal", "team", "platform"]


class RuntimeSpec(BaseModel):
    engine: str
    timeout_ms: int
    max_compute_cost_usd: float


class DependencySpec(BaseModel):
    skill_id: str
    version: Optional[str] = None


class SkillDefinition(BaseModel):
    meta: SkillMeta
    runtime: RuntimeSpec
    dependencies: List[DependencySpec] = Field(default_factory=list)
