"""
Learning Archive Logger — Sprint 0 stub.
Records skill execution events and validation outcomes for future
Learning Archive integration (Phase 3 / SkillOS v1.5).

In Sprint 0 this writes to a local JSONL file.
The human-approval gate is enforced: no entry reaches the archive
without an explicit `approved=True` flag.
"""
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any


DEFAULT_ARCHIVE_PATH = "learning_archive.jsonl"


class LearningArchiveLogger:
    def __init__(self, archive_path: str = DEFAULT_ARCHIVE_PATH):
        self.archive_path = Path(archive_path)

    def log(
        self,
        skill_id: str,
        event_type: str,
        payload: Dict[str, Any],
        approved: bool = False,
        approver: Optional[str] = None,
    ) -> None:
        """
        Write a learning event to the archive.

        Args:
            skill_id:   The skill this event relates to.
            event_type: A short label e.g. "validation_pass", "execution_error".
            payload:    Arbitrary structured data for the event.
            approved:   Human approval gate — must be True to persist.
            approver:   Identity of the approving human (optional).
        """
        if not approved:
            return  # Human-approval gate: do not write unapproved events

        record = {
            "ts": time.time(),
            "skill_id": skill_id,
            "event_type": event_type,
            "approver": approver,
            "payload": payload,
        }

        with self.archive_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")

    def read_all(self) -> list:
        """Return all archived events as a list of dicts."""
        if not self.archive_path.exists():
            return []
        records = []
        with self.archive_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records
