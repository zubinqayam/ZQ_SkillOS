import os
import tempfile
import pytest
from skillos.registry.repository import RegistryRepository
from skillos.db.session import DBSession
from skillos.schemas.s3_models import SkillDefinition


@pytest.fixture
def db():
    # Fix 2: temp file so connections share persistent state
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    session = DBSession(db_path=path)
    yield session
    os.unlink(path)


@pytest.fixture
def repo(db):
    return RegistryRepository(db)


def _make_skill(skill_id: str = "test-skill", version: str = "1.0.0") -> SkillDefinition:
    return SkillDefinition(
        meta={"id": skill_id, "version": version, "author": "T", "classification": "personal"},
        runtime={"engine": "python", "timeout_ms": 5000, "max_compute_cost_usd": 0.1},
    )


def test_register_and_get(repo):
    skill = _make_skill()
    repo.register_skill(skill, skill.model_dump_json())
    assert repo.skill_exists("test-skill")
    retrieved = repo.get_skill("test-skill")
    assert retrieved is not None
    assert retrieved.meta.id == "test-skill"


def test_list_skills(repo):
    skill = _make_skill()
    repo.register_skill(skill, skill.model_dump_json())
    skills = repo.list_skills()
    assert len(skills) == 1
    assert skills[0]["skill_id"] == "test-skill"


def test_version_immutability(repo):
    skill = _make_skill(version="1.0.0")
    manifest = skill.model_dump_json()
    repo.register_skill(skill, manifest)
    repo.register_skill(skill, manifest)  # Idempotent OK

    skill2 = _make_skill(version="1.0.0")
    skill2.runtime.timeout_ms = 9999
    with pytest.raises(ValueError):
        repo.register_skill(skill2, skill2.model_dump_json())


def test_semver_downgrade_rejected(repo):
    skill = _make_skill(version="1.2.0")
    repo.register_skill(skill, skill.model_dump_json())
    skill_old = _make_skill(version="1.1.0")
    with pytest.raises(ValueError, match="Version downgrade rejected"):
        repo.register_skill(skill_old, skill_old.model_dump_json())


def test_canonical_hash(repo):
    skill = _make_skill()
    repo.register_skill(skill, skill.model_dump_json())
    rows = repo.list_all_versions("test-skill")
    assert len(rows) == 1
    assert len(rows[0]["hash"]) == 64  # sha256 hex
