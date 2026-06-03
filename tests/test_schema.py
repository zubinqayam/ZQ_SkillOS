import pytest
from skillos.validator.schema_gate import SchemaGate

gate = SchemaGate()

VALID_YAML = """
meta:
  id: test-skill
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""

MISSING_META_YAML = """
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""

INVALID_CLASSIFICATION_YAML = """
meta:
  id: test-skill
  version: "1.0.0"
  author: "T"
  classification: unknown_class
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""

DUPLICATE_KEY_YAML = """
meta:
  id: test-skill
  id: duplicate
  version: "1.0.0"
  author: "T"
  classification: personal
runtime:
  engine: python
  timeout_ms: 5000
  max_compute_cost_usd: 0.1
"""


def test_valid_schema():
    result = gate.check(VALID_YAML)
    assert result.status.value == "PASS"


def test_missing_meta():
    result = gate.check(MISSING_META_YAML)
    assert result.status.value == "FAIL"


def test_invalid_classification():
    result = gate.check(INVALID_CLASSIFICATION_YAML)
    assert result.status.value == "FAIL"


def test_duplicate_keys():
    result = gate.check(DUPLICATE_KEY_YAML)
    assert result.status.value == "FAIL"


def test_empty_yaml():
    result = gate.check("")
    assert result.status.value == "FAIL"


def test_oversized_yaml():
    big = "a: " + "x" * (1024 * 1024 + 1)
    result = gate.check(big)
    assert result.status.value == "FAIL"
