from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import re
from typing import Mapping

from .artifacts import ArtifactTarget
from .kernel_binding import DEPENDENCY_FILE, parse_dependency_graph
from .rule_certificates import RuleCertificateError, render_rule_certificate
from .schema import ProofPlan


ARTIFACT_IDENTITY_SCHEMA_VERSION = 1
_IDENTITY_PREFIX = "artifact-v1-"
_FILE_MARKER = "__artifact_"


class ParameterizedArtifactError(ValueError):
    pass


@dataclass(frozen=True)
class ParameterizedArtifact:
    identity: str
    target: ArtifactTarget
    outputs: tuple[tuple[str, str], ...]

    @property
    def generated_source(self) -> str:
        for path, source in self.outputs:
            if path == self.target.generated_rocq:
                return source
        raise ParameterizedArtifactError(
            "parameterized artifact lacks its generated source"
        )


def artifact_identity_for_plan(plan: ProofPlan) -> str:
    """Return an opcode-name-independent identity for one source rule.

    The source coordinate distinguishes two rules with the same normalized
    semantics.  The NSIR/template payload prevents a changed rule at the same
    coordinate from silently reusing an old artifact slot.  Opcode and uop
    spellings are deliberately absent, so alpha-renaming does not affect the
    identity.
    """

    if plan.template_id is None:
        raise ParameterizedArtifactError(
            "cannot identify an artifact without a selected template"
        )
    payload = {
        "schema_version": ARTIFACT_IDENTITY_SCHEMA_VERSION,
        "source_version": plan.source_version,
        "source_commit": plan.source_commit,
        "source_file": plan.source_file,
        "source_line": plan.source_line,
        "nsir_fingerprint": plan.nsir_fingerprint,
        "template_id": plan.template_id,
        "template_bindings": list(plan.template_bindings),
    }
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode()
    return _IDENTITY_PREFIX + hashlib.sha256(canonical).hexdigest()[:20]


def _normalize_path(value: str) -> str:
    while value.startswith("./"):
        value = value[2:]
    return value


def _parameterized_path(path: str, identity: str, *, suffix: str) -> str:
    source = Path(_normalize_path(path))
    if source.suffix != suffix:
        raise ParameterizedArtifactError(
            f"expected a {suffix} artifact path: {path}"
        )
    token = identity.removeprefix(_IDENTITY_PREFIX)
    return source.with_name(
        f"{source.stem}{_FILE_MARKER}{token}{source.suffix}"
    ).as_posix()


def _nodes_reaching(
    graph: dict[str, tuple[str, ...]], start: str, target: str
) -> tuple[str, ...]:
    start = _normalize_path(start)
    target = _normalize_path(target)
    memo: dict[str, bool] = {}
    visiting: set[str] = set()

    def reaches(node: str) -> bool:
        node = _normalize_path(node)
        if node == target:
            return True
        if node in memo:
            return memo[node]
        if node in visiting:
            return False
        visiting.add(node)
        result = any(
            reaches(dependency)
            for dependency in graph.get(node, ())
            if dependency.endswith(".vo")
        )
        visiting.remove(node)
        memo[node] = result
        return result

    if not reaches(start):
        raise ParameterizedArtifactError(
            f"{start} does not depend on generated theorem {target}"
        )

    selected: set[str] = set()
    pending = [start]
    while pending:
        node = _normalize_path(pending.pop())
        if node in selected or not reaches(node):
            continue
        selected.add(node)
        pending.extend(
            dependency
            for dependency in graph.get(node, ())
            if dependency.endswith(".vo") and reaches(dependency)
        )
    return tuple(sorted(selected))


def _rename_modules(
    source: str,
    names: dict[str, str],
    *,
    own_module: str,
    require_own_reference: bool = True,
) -> str:
    result = source
    own_count = 0
    for old in sorted(names, key=len, reverse=True):
        new = names[old]
        result, count = re.subn(rf"\b{re.escape(old)}\b", new, result)
        if old == own_module:
            own_count = count
    if require_own_reference and own_count == 0:
        raise ParameterizedArtifactError(
            f"dependency clone does not declare or reference {own_module}"
        )
    return result


def parameterize_artifact(
    *,
    plan: ProofPlan,
    canonical: ArtifactTarget,
    generated_source: str,
    project_root: Path,
    source_overrides: Mapping[str, str] | None = None,
) -> ParameterizedArtifact:
    """Clone the generated-to-CRIS dependency slice into a rule-owned slot.

    Cloning every source node that can reach the canonical generated theorem
    is necessary: changing only the generated filename would leave the family
    CRIS theorem dependent on a different, canonical rule.
    """

    identity = artifact_identity_for_plan(plan)
    dependency_path = project_root / DEPENDENCY_FILE
    if not dependency_path.is_file():
        raise ParameterizedArtifactError(
            f"Rocq dependency graph is missing: {DEPENDENCY_FILE}"
        )
    graph = parse_dependency_graph(dependency_path.read_text())
    generated_vo = _normalize_path(
        str(Path(canonical.generated_rocq).with_suffix(".vo"))
    )
    kernel_vo = _normalize_path(canonical.kernel_artifact)
    nodes = _nodes_reaching(graph, kernel_vo, generated_vo)
    primary_sources = {
        Path(node).with_suffix(".v").as_posix() for node in nodes
    }

    selected_nodes = set(nodes)
    for override_path in sorted(source_overrides or {}):
        if Path(override_path).suffix != ".v":
            continue
        override_vo = _normalize_path(
            str(Path(override_path).with_suffix(".vo"))
        )
        try:
            selected_nodes.update(
                _nodes_reaching(graph, kernel_vo, override_vo)
            )
        except ParameterizedArtifactError:
            # Most providers are unrelated to a given rule.  A textual
            # reference is still caught by the source closure below.
            continue
    nodes = tuple(sorted(selected_nodes))

    source_paths: dict[str, str] = {}
    module_names: dict[str, str] = {}
    for node in nodes:
        if Path(node).suffix != ".vo":
            raise ParameterizedArtifactError(
                f"dependency slice contains a non-.vo node: {node}"
            )
        old_source = Path(node).with_suffix(".v").as_posix()
        new_source = _parameterized_path(old_source, identity, suffix=".v")
        source_paths[old_source] = new_source
        old_stem = Path(old_source).stem
        new_stem = Path(new_source).stem
        previous = module_names.get(old_stem)
        if previous is not None and previous != new_stem:
            raise ParameterizedArtifactError(
                f"dependency slice has ambiguous module basename {old_stem}"
            )
        module_names[old_stem] = new_stem

    canonical_generated = _normalize_path(canonical.generated_rocq)
    if canonical_generated not in source_paths:
        raise ParameterizedArtifactError(
            "dependency slice omitted the canonical generated source"
        )

    normalized_overrides = {
        _normalize_path(path): source
        for path, source in (source_overrides or {}).items()
    }

    def source_for(old_source: str) -> str:
        if old_source == canonical_generated:
            return generated_source
        override = normalized_overrides.get(old_source)
        if override is not None:
            return override
        path = project_root / old_source
        if not path.is_file():
            raise ParameterizedArtifactError(
                f"dependency source is missing: {old_source}"
            )
        return path.read_text()

    pending_sources = list(source_paths)
    while pending_sources:
        source = source_for(pending_sources.pop())
        for override_path in sorted(normalized_overrides):
            if override_path in source_paths:
                continue
            module = Path(override_path).stem
            if re.search(rf"\b{re.escape(module)}\b", source) is None:
                continue
            if module in module_names:
                raise ParameterizedArtifactError(
                    "dependency closure has ambiguous module basename "
                    f"{module}"
                )
            new_source = _parameterized_path(
                override_path, identity, suffix=".v"
            )
            source_paths[override_path] = new_source
            module_names[module] = Path(new_source).stem
            pending_sources.append(override_path)

    outputs: list[tuple[str, str]] = []
    for old_source, new_source in sorted(source_paths.items()):
        source = source_for(old_source)
        outputs.append(
            (
                new_source,
                _rename_modules(
                    source,
                    module_names,
                    own_module=Path(old_source).stem,
                    require_own_reference=(
                        old_source in primary_sources
                    ),
                ),
            )
        )

    generated_target = source_paths[canonical_generated]
    canonical_kernel_source = Path(kernel_vo).with_suffix(".v").as_posix()
    kernel_source = source_paths.get(canonical_kernel_source)
    if kernel_source is None:
        raise ParameterizedArtifactError(
            "dependency slice omitted the canonical kernel source"
        )
    target = ArtifactTarget(
        generated_rocq=generated_target,
        kernel_artifact=str(Path(kernel_source).with_suffix(".vo")),
    )
    return ParameterizedArtifact(
        identity=identity,
        target=target,
        outputs=tuple(outputs),
    )


def route_rule_artifact(
    *,
    plan: ProofPlan,
    canonical: ArtifactTarget,
    generated_source: str,
    project_root: Path,
    artifact_owners: Mapping[str, str],
    owner: str,
    auxiliary_sources: Mapping[str, str] = {},
) -> ParameterizedArtifact:
    """Allocate a canonical slot or a dependency-complete rule-owned slot.

    An owner map detects collisions inside one run.  The on-disk comparison is
    equally important: a prior run for another CPython revision may have left
    the canonical source populated even though the new process has an empty
    owner map.
    """

    identity = artifact_identity_for_plan(plan)
    parameterized_generated = _parameterized_path(
        canonical.generated_rocq,
        identity,
        suffix=".v",
    )
    generated_module_names = {
        Path(canonical.generated_rocq).stem: Path(parameterized_generated).stem,
    }
    selected_auxiliary: dict[str, tuple[str, str]] = {}
    pending_source = generated_source
    changed = True
    while changed:
        changed = False
        for auxiliary_path, auxiliary_source in auxiliary_sources.items():
            if Path(auxiliary_path).suffix != ".v":
                continue
            old_module = Path(auxiliary_path).stem
            if old_module in selected_auxiliary:
                continue
            if re.search(rf"\b{re.escape(old_module)}\b", pending_source) is None:
                continue
            new_path = _parameterized_path(
                auxiliary_path,
                identity,
                suffix=".v",
            )
            new_module = Path(new_path).stem
            selected_auxiliary[old_module] = (new_path, auxiliary_source)
            generated_module_names[old_module] = new_module
            pending_source += "\n" + auxiliary_source
            changed = True
    parameterized_source = _rename_modules(
        generated_source,
        generated_module_names,
        own_module=Path(canonical.generated_rocq).stem,
    )
    parameterized_auxiliary = tuple(
        (
            new_path,
            _rename_modules(
                auxiliary_source,
                generated_module_names,
                own_module=old_module,
            ),
        )
        for old_module, (new_path, auxiliary_source) in sorted(
            selected_auxiliary.items()
        )
    )
    certificate_plan = plan if plan.artifact_identity == identity else replace(
        plan,
        artifact_identity=identity,
    )
    try:
        rule_certificate = render_rule_certificate(
            plan=certificate_plan,
            generated_rocq=parameterized_generated,
        )
    except RuleCertificateError as error:
        raise ParameterizedArtifactError(str(error)) from error
    if rule_certificate is not None:
        certificate_path, certificate_source = rule_certificate
        routed = ParameterizedArtifact(
            identity=identity,
            target=ArtifactTarget(
                generated_rocq=parameterized_generated,
                kernel_artifact=str(Path(certificate_path).with_suffix(".vo")),
            ),
            outputs=(
                (parameterized_generated, parameterized_source),
                *parameterized_auxiliary,
                (certificate_path, certificate_source),
            ),
        )
    elif (
        canonical.kernel_artifact
        == str(Path(canonical.generated_rocq).with_suffix(".vo"))
        and parameterized_auxiliary
    ):
        # A generated refutation adapter is itself the kernel target.  Clone
        # every selected source certificate with the same rule identity so a
        # later revision cannot silently change the witness underneath an
        # otherwise immutable adapter.
        routed = ParameterizedArtifact(
            identity=identity,
            target=ArtifactTarget(
                generated_rocq=parameterized_generated,
                kernel_artifact=str(
                    Path(parameterized_generated).with_suffix(".vo")
                ),
            ),
            outputs=(
                (parameterized_generated, parameterized_source),
                *parameterized_auxiliary,
            ),
        )
    else:
        previous = artifact_owners.get(canonical.generated_rocq)
        canonical_path = project_root / _normalize_path(canonical.generated_rocq)
        try:
            canonical_matches = canonical_path.read_text() == generated_source
        except FileNotFoundError:
            # A fresh output root has no prior revision to collide with, so
            # the first owner may allocate the canonical slot.  An existing
            # mismatching source still requires a dependency-complete clone.
            canonical_matches = True
        if (previous is None or previous == owner) and canonical_matches:
            routed = ParameterizedArtifact(
                identity=identity,
                target=canonical,
                outputs=((canonical.generated_rocq, generated_source),),
            )
        else:
            routed = parameterize_artifact(
                plan=plan,
                canonical=canonical,
                generated_source=generated_source,
                project_root=project_root,
                source_overrides=auxiliary_sources,
            )
    slot_owner = artifact_owners.get(routed.target.generated_rocq)
    if slot_owner is not None and slot_owner != owner:
        raise ParameterizedArtifactError(
            "parameterized artifact identity collision with "
            f"{slot_owner}: {routed.target.generated_rocq}"
        )
    return routed
