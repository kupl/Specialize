from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path

from .schema import ProofPlan
from .goal_soundness import (
    GoalSoundnessError,
    validate_goal_soundness_entry,
)


DEPENDENCY_FILE = ".Makefile.coq.d"


class KernelBindingError(ValueError):
    pass


@dataclass(frozen=True)
class KernelDependencyEvidence:
    generated_kernel_artifact: str
    generated_kernel_artifact_sha256: str
    dependency_path: tuple[str, ...]
    dependency_path_sha256: str


def _normalize_path(value: str) -> str:
    while value.startswith("./"):
        value = value[2:]
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dependency_path_sha256(path: tuple[str, ...]) -> str:
    payload = json.dumps(
        list(path),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def parse_dependency_graph(text: str) -> dict[str, tuple[str, ...]]:
    graph: dict[str, set[str]] = {}
    logical = text.replace("\\\n", " ")
    for line in logical.splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        targets_text, dependencies_text = line.split(":", 1)
        targets = tuple(
            _normalize_path(item) for item in targets_text.split() if item
        )
        dependencies = {
            _normalize_path(item)
            for item in dependencies_text.split()
            if item
        }
        for target in targets:
            graph.setdefault(target, set()).update(dependencies)
    return {
        target: tuple(sorted(dependencies))
        for target, dependencies in graph.items()
    }


def find_dependency_path(
    graph: dict[str, tuple[str, ...]],
    start: str,
    target: str,
) -> tuple[str, ...] | None:
    start = _normalize_path(start)
    target = _normalize_path(target)
    queue: deque[tuple[str, tuple[str, ...]]] = deque(((start, (start,)),))
    visited = {start}
    while queue:
        current, path = queue.popleft()
        if current == target:
            return path
        for dependency in graph.get(current, ()):
            if dependency in visited:
                continue
            visited.add(dependency)
            queue.append((dependency, path + (dependency,)))
    return None


def dependency_closure(
    graph: dict[str, tuple[str, ...]], start: str
) -> tuple[str, ...]:
    """Return the transitive Rocq-kernel dependency closure of ``start``."""

    start = _normalize_path(start)
    queue = deque((start,))
    visited: set[str] = set()
    while queue:
        current = queue.popleft()
        if current in visited:
            continue
        visited.add(current)
        queue.extend(
            dependency
            for dependency in graph.get(current, ())
            if dependency.endswith(".vo") and dependency not in visited
        )
    return tuple(sorted(visited))


def _validate_rule_certificate_closure(
    *,
    graph: dict[str, tuple[str, ...]],
    kernel: str,
    generated_kernel: str,
) -> None:
    """Reject revision-mutable generated siblings in rule-local proofs."""

    if "RuleCRISProof__artifact_" not in Path(kernel).stem:
        return
    generated_dependencies = tuple(
        dependency
        for dependency in dependency_closure(graph, kernel)
        if "/generated/" in f"/{dependency}"
    )
    marker = "__artifact_"
    kernel_stem = Path(kernel).stem
    token = kernel_stem.rsplit(marker, 1)[-1]
    unexpected = tuple(
        dependency
        for dependency in generated_dependencies
        if dependency != generated_kernel
        and not Path(dependency).stem.endswith(f"{marker}{token}")
    )
    if unexpected:
        raise KernelBindingError(
            "rule-specific certificate depends on mutable generated siblings: "
            + ", ".join(unexpected)
        )


def _validate_goal_soundness_dependency(
    *,
    plan: ProofPlan,
    graph: dict[str, tuple[str, ...]],
    generated_kernel: str,
    project_root: Path,
) -> tuple[str, ...]:
    if plan.goal_directed_proof is None:
        raise KernelBindingError("kernel-bound plan has no goal-directed proof")
    try:
        entry = validate_goal_soundness_entry(
            plan.goal_directed_proof, project_root
        )
    except GoalSoundnessError as error:
        raise KernelBindingError(
            f"goal soundness inventory failed: {error}"
        ) from error
    target = entry.dependency_kernel_artifact
    path = find_dependency_path(graph, generated_kernel, target)
    if path is None:
        raise KernelBindingError(
            f"{generated_kernel} does not depend on goal theorem artifact {target}"
        )
    return path


def kernel_dependency_evidence(
    *,
    generated_rocq: str,
    kernel_artifact: str,
    project_root: Path,
) -> KernelDependencyEvidence:
    generated_source = Path(generated_rocq)
    if generated_source.suffix != ".v":
        raise KernelBindingError(
            f"generated Rocq source is not a .v module: {generated_rocq}"
        )
    generated_kernel = _normalize_path(
        str(generated_source.with_suffix(".vo"))
    )
    kernel = _normalize_path(kernel_artifact)
    dependency_file = project_root / DEPENDENCY_FILE
    if not dependency_file.is_file():
        raise KernelBindingError(
            f"Rocq dependency graph is missing: {DEPENDENCY_FILE}"
        )
    generated_kernel_path = project_root / generated_kernel
    if not generated_kernel_path.is_file():
        raise KernelBindingError(
            f"generated theorem was not kernel-compiled: {generated_kernel}"
        )
    graph = parse_dependency_graph(dependency_file.read_text())
    path = find_dependency_path(graph, kernel, generated_kernel)
    if path is None:
        raise KernelBindingError(
            f"{kernel} does not depend on generated theorem {generated_kernel}"
        )
    _validate_rule_certificate_closure(
        graph=graph,
        kernel=kernel,
        generated_kernel=generated_kernel,
    )
    return KernelDependencyEvidence(
        generated_kernel_artifact=generated_kernel,
        generated_kernel_artifact_sha256=_sha256_file(generated_kernel_path),
        dependency_path=path,
        dependency_path_sha256=dependency_path_sha256(path),
    )


def mark_kernel_binding_validated(
    plan: ProofPlan, project_root: Path
) -> ProofPlan:
    if plan.generated_rocq is None or plan.kernel_artifact is None:
        raise KernelBindingError(
            f"{plan.opcode} has no generated/kernel artifact pair"
        )
    evidence = kernel_dependency_evidence(
        generated_rocq=plan.generated_rocq,
        kernel_artifact=plan.kernel_artifact,
        project_root=project_root,
    )
    dependency_file = project_root / DEPENDENCY_FILE
    graph = parse_dependency_graph(dependency_file.read_text())
    goal_dependency_path = _validate_goal_soundness_dependency(
        plan=plan,
        graph=graph,
        generated_kernel=evidence.generated_kernel_artifact,
        project_root=project_root,
    )
    return replace(
        plan,
        generated_kernel_artifact=evidence.generated_kernel_artifact,
        generated_kernel_artifact_sha256=(
            evidence.generated_kernel_artifact_sha256
        ),
        kernel_dependency_path=evidence.dependency_path,
        kernel_dependency_path_sha256=evidence.dependency_path_sha256,
        goal_kernel_dependency_path=goal_dependency_path,
        goal_kernel_dependency_path_sha256=dependency_path_sha256(
            goal_dependency_path
        ),
        kernel_binding_validation_status="passed",
    )


def _is_compcert_plan(plan: ProofPlan) -> bool:
    return any(
        contract.source_contract.startswith("compcert-")
        for contract in plan.contracts
    )


def mark_compcert_kernel_binding_validated(
    plan: ProofPlan,
    project_root: Path,
    *,
    specialization_source: str,
    specialization_kernel: str,
) -> ProofPlan:
    """Bind an isolated CompCert-switch top theorem to the common schema."""

    if (
        not _is_compcert_plan(plan)
        or plan.generated_rocq is None
        or plan.kernel_artifact is None
        or plan.goal_directed_proof is None
    ):
        raise KernelBindingError(
            "CompCert kernel binding lacks a derived plan/artifact pair"
        )
    project_root = project_root.resolve()
    source_path = (project_root / plan.generated_rocq).resolve()
    kernel_path = (project_root / plan.kernel_artifact).resolve()
    specialization_source_path = (
        project_root / specialization_source
    ).resolve()
    specialization_kernel_path = (
        project_root / specialization_kernel
    ).resolve()
    for path in (
        source_path,
        kernel_path,
        specialization_source_path,
        specialization_kernel_path,
    ):
        if not path.is_relative_to(project_root) or not path.is_file():
            raise KernelBindingError(
                f"isolated CompCert dependency is missing: {path}"
            )
    canonical = project_root / "sequential/cpython_common/Specialization.v"
    if (
        not canonical.is_file()
        or _sha256_file(canonical) != _sha256_file(specialization_source_path)
    ):
        raise KernelBindingError(
            "isolated CompCert specialization schema differs from canonical source"
        )
    try:
        validate_goal_soundness_entry(plan.goal_directed_proof, project_root)
    except GoalSoundnessError as error:
        raise KernelBindingError(
            f"goal soundness inventory failed: {error}"
        ) from error
    generated_kernel = _normalize_path(plan.kernel_artifact)
    if generated_kernel != _normalize_path(
        str(Path(plan.generated_rocq).with_suffix(".vo"))
    ):
        raise KernelBindingError(
            "isolated CompCert kernel is not the generated source artifact"
        )
    dependency_path = (generated_kernel,)
    goal_dependency_path = (
        generated_kernel,
        _normalize_path(specialization_kernel),
    )
    return replace(
        plan,
        generated_kernel_artifact=generated_kernel,
        generated_kernel_artifact_sha256=_sha256_file(kernel_path),
        kernel_dependency_path=dependency_path,
        kernel_dependency_path_sha256=dependency_path_sha256(dependency_path),
        goal_kernel_dependency_path=goal_dependency_path,
        goal_kernel_dependency_path_sha256=dependency_path_sha256(
            goal_dependency_path
        ),
        kernel_binding_validation_status="passed",
    )


def validate_recorded_kernel_binding(
    plan: ProofPlan, project_root: Path
) -> None:
    if plan.kernel_binding_validation_status != "passed":
        raise KernelBindingError("kernel dependency binding was not validated")
    if plan.generated_rocq is None or plan.kernel_artifact is None:
        raise KernelBindingError("validated binding lacks source/kernel artifacts")
    if _is_compcert_plan(plan):
        if len(plan.goal_kernel_dependency_path) != 2:
            raise KernelBindingError(
                "isolated CompCert goal dependency path changed"
            )
        expected = mark_compcert_kernel_binding_validated(
            replace(
                plan,
                generated_kernel_artifact=None,
                generated_kernel_artifact_sha256=None,
                kernel_dependency_path=(),
                kernel_dependency_path_sha256=None,
                goal_kernel_dependency_path=(),
                goal_kernel_dependency_path_sha256=None,
                kernel_binding_validation_status="not-run",
            ),
            project_root,
            specialization_source=str(
                Path(plan.goal_kernel_dependency_path[1]).with_suffix(".v")
            ),
            specialization_kernel=plan.goal_kernel_dependency_path[1],
        )
        recorded = (
            plan.generated_kernel_artifact,
            plan.generated_kernel_artifact_sha256,
            plan.kernel_dependency_path,
            plan.kernel_dependency_path_sha256,
            plan.goal_kernel_dependency_path,
            plan.goal_kernel_dependency_path_sha256,
        )
        recomputed = (
            expected.generated_kernel_artifact,
            expected.generated_kernel_artifact_sha256,
            expected.kernel_dependency_path,
            expected.kernel_dependency_path_sha256,
            expected.goal_kernel_dependency_path,
            expected.goal_kernel_dependency_path_sha256,
        )
        if recorded != recomputed:
            raise KernelBindingError(
                "recorded isolated CompCert dependency evidence changed"
            )
        return
    evidence = kernel_dependency_evidence(
        generated_rocq=plan.generated_rocq,
        kernel_artifact=plan.kernel_artifact,
        project_root=project_root,
    )
    graph = parse_dependency_graph((project_root / DEPENDENCY_FILE).read_text())
    goal_dependency_path = _validate_goal_soundness_dependency(
        plan=plan,
        graph=graph,
        generated_kernel=evidence.generated_kernel_artifact,
        project_root=project_root,
    )
    recorded = (
        plan.generated_kernel_artifact,
        plan.generated_kernel_artifact_sha256,
        plan.kernel_dependency_path,
        plan.kernel_dependency_path_sha256,
    )
    expected = (
        evidence.generated_kernel_artifact,
        evidence.generated_kernel_artifact_sha256,
        evidence.dependency_path,
        evidence.dependency_path_sha256,
    )
    if recorded != expected:
        raise KernelBindingError(
            "recorded generated-module dependency evidence does not match "
            "the Rocq dependency graph"
        )
    recorded_goal = (
        plan.goal_kernel_dependency_path,
        plan.goal_kernel_dependency_path_sha256,
    )
    expected_goal = (
        goal_dependency_path,
        dependency_path_sha256(goal_dependency_path),
    )
    if recorded_goal != expected_goal:
        raise KernelBindingError(
            "recorded goal-theorem dependency evidence does not match "
            "the Rocq dependency graph"
        )
