from pathlib import Path
from typing import Union, List, Dict, Optional, Set
import yaml
from skillos.schemas.s3_models import SkillDefinition, DependencySpec
from skillos.validator.result_models import GateResult, Status
from skillos.registry.repository import RegistryRepository
from skillos.validator.schema_gate import _UniqueKeyLoader, MAX_YAML_SIZE_BYTES


class DependencyDepthExceeded(Exception):
    """Raised when dependency graph traversal exceeds MAX_GRAPH_DEPTH."""


class DependencyGate:
    MAX_GRAPH_DEPTH = 100

    def __init__(self, registry: RegistryRepository):
        self.registry = registry

    def check(self, source: Union[str, Path]) -> GateResult:
        try:
            if isinstance(source, Path):
                if not source.exists():
                    return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason=f"File not found: {source}")
                raw_text = source.read_text(encoding="utf-8", errors="strict")
            else:
                raw_text = source

            if len(raw_text.encode("utf-8")) > MAX_YAML_SIZE_BYTES:
                return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason="YAML too large")

            raw = yaml.load(raw_text, Loader=_UniqueKeyLoader)
            if not isinstance(raw, dict):
                return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason="Invalid YAML map")

            skill = SkillDefinition(**raw)
            deps = skill.dependencies

            if not deps:
                return GateResult(gate_name="Dependency Gate", status=Status.PASS, details=["No dependencies declared"])

            missing = [dep.skill_id for dep in deps if not self.registry.skill_exists(dep.skill_id)]
            if missing:
                return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason=f"Missing dependencies: {', '.join(missing)}")

            try:
                cycle = self._detect_cycle_iterative(skill.meta.id, deps)
            except DependencyDepthExceeded as e:
                # Fix 4: proper exception instead of fake cycle sentinel
                return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason=str(e))

            if cycle:
                return GateResult(gate_name="Dependency Gate", status=Status.FAIL,
                                  reason=f"Circular dependency: {' -> '.join(cycle)}",
                                  details=["DAG-001 Circular Dependency"])

            return GateResult(gate_name="Dependency Gate", status=Status.PASS,
                              details=[f"All {len(deps)} dependencies resolved"])

        except Exception as e:
            return GateResult(gate_name="Dependency Gate", status=Status.FAIL, reason=str(e))

    def _detect_cycle_iterative(self, root_id: str, direct_deps: List[DependencySpec]) -> Optional[List[str]]:
        graph: Dict[str, List[str]] = {root_id: [d.skill_id for d in direct_deps]}
        stack = [(root_id, [root_id], 0)]
        rec_stack: Set[str] = set()
        visited: Set[str] = set()

        while stack:
            node, path, state = stack.pop()
            if state == 1:
                rec_stack.discard(node)
                continue
            if node in rec_stack:
                return path[path.index(node):] + [node]
            if node in visited:
                continue

            visited.add(node)
            rec_stack.add(node)
            stack.append((node, path, 1))

            if len(path) > self.MAX_GRAPH_DEPTH:
                raise DependencyDepthExceeded(
                    f"Dependency graph exceeds maximum depth of {self.MAX_GRAPH_DEPTH}"
                )

            if node not in graph:
                dep_skill = self.registry.get_skill(node)
                graph[node] = [d.skill_id for d in dep_skill.dependencies] if dep_skill else []

            for neighbor in reversed(graph.get(node, [])):
                if neighbor in rec_stack:
                    return path[path.index(neighbor):] + [neighbor]
                if neighbor not in visited:
                    stack.append((neighbor, path + [neighbor], 0))

        return None
