from pathlib import Path
from typing import Union
import yaml
from yaml.loader import SafeLoader
from skillos.schemas.s3_models import SkillDefinition
from skillos.validator.result_models import GateResult, Status

MAX_YAML_SIZE_BYTES = 1024 * 1024  # 1 MB


class _UniqueKeyLoader(SafeLoader):
    pass


def _construct_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"Duplicate YAML key: {key}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


class SchemaGate:
    def check(self, source: Union[str, Path]) -> GateResult:
        try:
            if isinstance(source, Path):
                if not source.exists():
                    return GateResult(gate_name="Schema Gate", status=Status.FAIL, reason=f"File not found: {source}")
                raw_text = source.read_text(encoding="utf-8", errors="strict")
            else:
                raw_text = source

            if len(raw_text.encode("utf-8")) > MAX_YAML_SIZE_BYTES:
                return GateResult(gate_name="Schema Gate", status=Status.FAIL, reason="YAML exceeds max size (1 MB)")

            raw = yaml.load(raw_text, Loader=_UniqueKeyLoader)
            if not isinstance(raw, dict):
                return GateResult(gate_name="Schema Gate", status=Status.FAIL, reason="YAML root must be a mapping")

            SkillDefinition(**raw)
            return GateResult(gate_name="Schema Gate", status=Status.PASS, details=["Schema valid"])
        except Exception as e:
            return GateResult(gate_name="Schema Gate", status=Status.FAIL, reason=str(e))
