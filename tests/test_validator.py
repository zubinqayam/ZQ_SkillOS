import os
import tempfile
import pytest
from skillos.validator.result_models import GateResult, Status, ValidationResult
from skillos.validator.security_gate import SecurityGate
from skillos.validator.dependency_gate import DependencyGate, DependencyDepthExceeded
from skillos.registry.repository import RegistryRepository
from skillos.db.session import DBSession
from skillos.schemas.s3_models import SkillDefinition


# ── result_models ─────────────────────────────────────────────────────────────

def test_gate_result_defaults():
    r = GateResult(gate_name="Test Gate", status=Status.PASS)
    assert r.details == []
    assert r.reason is None


def test_validation_result_structure():
    gates = [
        GateResult(gate_name="Schema Gate", status=Status.PASS),
        GateResult(gate_name="Security Gate", status=Status.PASS),
    ]
    vr = ValidationResult(overall=Status.PASS, gates=gates, skill_id="my-skill", version="1.0.0")
    assert len(vr.gates) == 2
    assert vr.overall.value == "PASS"


# ── security_gate ─────────────────────────────────────────────────────────────

security_gate = SecurityGate()

CLEAN_YAML = """
meta:
  id: clean-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""

SECRET_YAML = """
meta:
  id: leaky-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
provider:
  api_key: sk-abcdefghij1234567890abcdefghij1234567890
"""


def test_security_clean():
    result = security_gate.check(CLEAN_YAML)
    assert result.status.value == "PASS"


def test_security_detects_hardcoded_key():
    result = security_gate.check(SECRET_YAML)
    assert result.status.value == "FAIL"
    assert any("API key" in d or "secret" in d.lower() for d in result.details)


def test_security_blocked_field():
    yaml_with_password = CLEAN_YAML + "\npassword: mysecretvalue1234567890\n"
    result = security_gate.check(yaml_with_password)
    assert result.status.value == "FAIL"


# ── dependency_gate ───────────────────────────────────────────────────────────

@pytest.fixture
def temp_repo():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db = DBSession(db_path=path)
    repo = RegistryRepository(db)
    yield repo
    os.unlink(path)


NO_DEP_YAML = """
meta:
  id: root-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""

MISSING_DEP_YAML = """
meta:
  id: root-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
dependencies:
  - skill_id: non-existent-skill
"""


def test_dep_gate_no_deps(temp_repo):
    gate = DependencyGate(temp_repo)
    result = gate.check(NO_DEP_YAML)
    assert result.status.value == "PASS"


def test_dep_gate_missing_dep(temp_repo):
    gate = DependencyGate(temp_repo)
    result = gate.check(MISSING_DEP_YAML)
    assert result.status.value == "FAIL"
    assert "non-existent-skill" in (result.reason or "")


def test_dep_gate_resolved_dep(temp_repo):
    dep_skill = SkillDefinition(
        meta={"id": "dep-skill", "version": "1.0.0", "author": "T", "classification": "personal"},
        runtime={"engine": "python", "timeout_ms": 1000, "max_compute_cost_usd": 0.01},
    )
    temp_repo.register_skill(dep_skill, dep_skill.model_dump_json())

    yaml_with_dep = """
meta:
  id: root-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
dependencies:
  - skill_id: dep-skill
"""
    gate = DependencyGate(temp_repo)
    result = gate.check(yaml_with_dep)
    assert result.status.value == "PASS"
