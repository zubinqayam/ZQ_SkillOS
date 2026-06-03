"""
Security Gate — Stage 2 validation.
Scans YAML manifest for hardcoded secrets, forbidden patterns, and
structural security violations.
"""
import re
from pathlib import Path
from typing import Union, List, Tuple
import yaml
from skillos.validator.result_models import GateResult, Status
from skillos.validator.schema_gate import _UniqueKeyLoader, MAX_YAML_SIZE_BYTES

# Patterns that indicate a hardcoded secret
_SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("hardcoded API key (sk-)",      re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("hardcoded API key (sk-proj-)", re.compile(r"sk-proj-[A-Za-z0-9\-_]{20,}")),
    ("AWS access key",               re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private key block",            re.compile(r"-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY-----")),
    ("generic secret assignment",    re.compile(r"(?i)(password|secret|token|api_key|apikey)\s*[:=]\s*['"]{0,1}[A-Za-z0-9+/=]{16,}")),
]

# Fields that must NOT reference environment / provider values directly
_BLOCKED_FIELDS = {"password", "secret", "token", "api_key", "apikey", "private_key"}


class SecurityGate:
    def check(self, source: Union[str, Path]) -> GateResult:
        try:
            if isinstance(source, Path):
                if not source.exists():
                    return GateResult(gate_name="Security Gate", status=Status.FAIL, reason=f"File not found: {source}")
                raw_text = source.read_text(encoding="utf-8", errors="strict")
            else:
                raw_text = source

            if len(raw_text.encode("utf-8")) > MAX_YAML_SIZE_BYTES:
                return GateResult(gate_name="Security Gate", status=Status.FAIL, reason="File too large to scan")

            issues: List[str] = []

            # Pattern scan over raw text
            for label, pattern in _SECRET_PATTERNS:
                if pattern.search(raw_text):
                    issues.append(f"Possible {label} detected")

            # Structural scan over parsed YAML keys
            try:
                raw = yaml.load(raw_text, Loader=_UniqueKeyLoader)
                if isinstance(raw, dict):
                    self._scan_keys(raw, issues)
            except Exception:
                pass  # Schema gate handles parse errors

            if issues:
                return GateResult(
                    gate_name="Security Gate",
                    status=Status.FAIL,
                    reason=f"{len(issues)} security issue(s) found",
                    details=issues,
                )

            return GateResult(gate_name="Security Gate", status=Status.PASS, details=["No secrets or blocked fields detected"])

        except Exception as e:
            return GateResult(gate_name="Security Gate", status=Status.FAIL, reason=str(e))

    def _scan_keys(self, obj, issues: List[str], depth: int = 0):
        if depth > 20:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                if str(k).lower() in _BLOCKED_FIELDS and v:
                    issues.append(f"Blocked field with value present: '{k}'")
                self._scan_keys(v, issues, depth + 1)
        elif isinstance(obj, list):
            for item in obj:
                self._scan_keys(item, issues, depth + 1)
