# ZQ SkillOS — Sprint 0 RC2

**Release:** `v0.1.0-sprint0-rc2`
**Trace ID:** `ZQ-SKILLOS-SPRINT0-RC2-FIX-V1`

## RC2 Fixes Applied

| # | Issue | File | Fix |
|---|-------|------|-----|
| 1 | Missing `Field` import | `validator/result_models.py` | Added `from pydantic import BaseModel, Field` |
| 2 | SQLite `:memory:` isolation | `tests/test_registry.py` | Replaced with `tempfile.mkstemp()` |
| 3 | SemVer downgrade not blocked | `registry/repository.py` | Added `_parse_semver` enforcement in `register_skill()` |
| 4 | Depth limit returns fake cycle | `validator/dependency_gate.py` | `DependencyDepthExceeded` exception + clean `GateResult` |
| 5 | Missing `AuthenticationError` / `APIConnectionError` | `adapters/openai_driver.py` | Both error types added |

## Quick Start

```bash
pip install -e .
zq init db
zq registry add skills/zq_alga_s3.yaml
zq registry add skills/zq_mrq_s3.yaml
pytest
```

Expected: **all tests pass** (Sprint 0 scope).
