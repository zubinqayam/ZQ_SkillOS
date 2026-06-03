import hashlib
import json
from typing import List, Optional, Dict, Any
import yaml
from skillos.db.session import DBSession
from skillos.schemas.s3_models import SkillDefinition


class RegistryRepository:
    def __init__(self, db: Optional[DBSession] = None):
        self.db = db or DBSession()

    def _canonical_json(self, manifest_dict: Dict[str, Any]) -> str:
        return json.dumps(manifest_dict, sort_keys=True, separators=(",", ":"))

    def _parse_semver(self, version: str) -> tuple:
        """Parse a semver string into a comparable integer tuple."""
        parts = version.split(".")
        return tuple(int(p) for p in parts)

    def register_skill(self, skill: SkillDefinition, manifest_json: str) -> bool:
        raw_dict = yaml.safe_load(manifest_json)
        if not isinstance(raw_dict, dict):
            raise ValueError("Manifest must be a valid YAML dict")
        canonical = self._canonical_json(raw_dict)
        h = hashlib.sha256(canonical.encode()).hexdigest()

        with self.db.connection() as conn:
            # Fix 3: SemVer downgrade guard
            existing = conn.execute(
                "SELECT current_version FROM skills WHERE skill_id = ?",
                (skill.meta.id,),
            ).fetchone()

            if existing:
                current_sv = self._parse_semver(existing["current_version"])
                new_sv = self._parse_semver(skill.meta.version)
                if new_sv < current_sv:
                    raise ValueError(
                        f"Version downgrade rejected: {skill.meta.version} < {existing['current_version']}"
                    )

            conn.execute(
                """
                INSERT INTO skills (skill_id, current_version)
                VALUES (?, ?)
                ON CONFLICT(skill_id) DO UPDATE SET
                    current_version=excluded.current_version
                """,
                (skill.meta.id, skill.meta.version),
            )

            existing_version = conn.execute(
                "SELECT hash FROM skill_versions WHERE skill_id = ? AND version = ?",
                (skill.meta.id, skill.meta.version),
            ).fetchone()

            if existing_version:
                if existing_version["hash"] == h:
                    return True  # Idempotent
                raise ValueError(
                    f"Version {skill.meta.version} of {skill.meta.id} already exists with different content. "
                    "Bump version to register changes."
                )

            conn.execute(
                "INSERT INTO skill_versions (skill_id, version, manifest_json, hash) VALUES (?, ?, ?, ?)",
                (skill.meta.id, skill.meta.version, manifest_json, h),
            )
        return True

    def get_skill(self, skill_id: str, version: Optional[str] = None) -> Optional[SkillDefinition]:
        with self.db.connection() as conn:
            if version:
                row = conn.execute(
                    "SELECT manifest_json FROM skill_versions WHERE skill_id=? AND version=?",
                    (skill_id, version),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT manifest_json FROM skill_versions sv
                    JOIN skills s ON s.skill_id = sv.skill_id AND s.current_version = sv.version
                    WHERE sv.skill_id=?
                    """,
                    (skill_id,),
                ).fetchone()
            if row:
                raw = yaml.safe_load(row["manifest_json"])
                return SkillDefinition(**raw)
            return None

    def skill_exists(self, skill_id: str) -> bool:
        with self.db.connection() as conn:
            return conn.execute("SELECT 1 FROM skills WHERE skill_id=?", (skill_id,)).fetchone() is not None

    def list_skills(self) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT s.skill_id, s.current_version, sv.hash
                FROM skills s
                JOIN skill_versions sv ON s.skill_id = sv.skill_id AND s.current_version = sv.version
                ORDER BY s.skill_id
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def list_all_versions(self, skill_id: str) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT version, hash, created_at FROM skill_versions WHERE skill_id = ? ORDER BY version",
                (skill_id,),
            ).fetchall()
            return [dict(r) for r in rows]
