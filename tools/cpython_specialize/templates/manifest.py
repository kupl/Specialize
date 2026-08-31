from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Iterable

from .contracts import PROFILE_EXCLUSIONS
from .registry import registered_extraction_adapters
from .renderer_terminal_catalog import registered_renderer_terminals
from .schema import ProofPlan
from .typed_effect_grammar import TYPED_EFFECT_PRODUCTIONS


RUN_MANIFEST_SCHEMA_VERSION = 2
PROOF_PROFILE_ID = "cpython-specialization-initial-exclusions.v1"
OBSERVATION_BOUNDARY_ID = "cris-conditional-contextual-refinement.v1"


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_text(content: str) -> str:
    return sha256_bytes(content.encode())


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _sha256_paths(root: Path, paths: Iterable[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted({item.resolve() for item in paths}, key=str):
        relative = path.relative_to(root.resolve()).as_posix()
        digest.update(relative.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _git_revision(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return result.stdout.strip()


def _git_tracked_dirty(root: Path) -> bool | None:
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return bool(result.stdout.strip())


def rocq_version(project_root: Path) -> str:
    local = project_root / "_opam/bin/rocq"
    command = str(local) if local.is_file() else "rocq"
    try:
        result = subprocess.run(
            [command, "--version"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return "\n".join(line.rstrip() for line in result.stdout.splitlines())


def _implementation_hash(project_root: Path) -> str:
    python_root = project_root / "tools/cpython_specialize"
    paths = [
        path
        for path in python_root.rglob("*.py")
        if "tests" not in path.parts
        and "generated" not in path.parts
        and "__pycache__" not in path.parts
    ]
    paths.extend(
        path
        for path in (project_root / "sequential").rglob("*.v")
        if "generated" not in path.parts
        and "__artifact_" not in path.name
    )
    paths.append(project_root / "Makefile")
    return _sha256_paths(project_root, paths)


def _analyzer_hash(cpython_root: Path) -> str:
    analyzer_root = cpython_root / "Tools/cases_generator"
    return _sha256_paths(
        cpython_root,
        tuple(analyzer_root.rglob("*.py")),
    )


def _template_registry_hash() -> str:
    payload = {
        "typed_effect_productions": [
            asdict(production) for production in TYPED_EFFECT_PRODUCTIONS
        ],
        "renderer_terminals": [
            {
                "terminal_id": terminal.terminal_id,
                "production": terminal.production,
                "semantic_sha256": terminal.semantic_sha256,
            }
            for terminal in registered_renderer_terminals()
        ],
    }
    return sha256_text(canonical_json(payload))


def _contract_registry_paths(project_root: Path) -> tuple[Path, ...]:
    """Return every source whose bytes define the trusted contract registry."""

    return (
            project_root / "tools/cpython_specialize/helper_semantics.py",
            project_root / "tools/cpython_specialize/predicate_semantics.py",
            project_root / "tools/cpython_specialize/atomic_contract_catalog.py",
            project_root / "tools/cpython_specialize/reviewed_atomic_catalog.py",
            project_root / "tools/cpython_specialize/reviewed_atomic_catalog.json",
            project_root
            / "tools/cpython_specialize/templates/renderer_terminals.json",
            project_root
            / "tools/cpython_specialize/templates/action_precondition_semantics.py",
            project_root
            / "tools/cpython_specialize/templates/structural_adapter_semantics.py",
            project_root
            / "tools/cpython_specialize/templates/direct_adapter_semantics.py",
            project_root
            / "tools/cpython_specialize/templates/direct_atomic_semantics.py",
            project_root
            / "tools/cpython_specialize/templates/helper_atomic_semantics.py",
            project_root
            / "tools/cpython_specialize/templates/structural_atomic_binding.py",
            project_root / "tools/cpython_specialize/templates/contracts.py",
            project_root / "tools/cpython_specialize/templates/contract_lint.py",
    )


def _contract_registry_hash(project_root: Path) -> str:
    return _sha256_paths(
        project_root,
        _contract_registry_paths(project_root),
    )


def semantic_backend_hash(project_root: Path) -> str:
    """Hash proof backends independently from template/contract registries."""

    backend_paths = (
        project_root / "tools/cpython_specialize/effect_ir.py",
        project_root / "tools/cpython_specialize/rocq_codegen.py",
        project_root / "tools/cpython_specialize/templates/adapter_synthesis.py",
        project_root / "tools/cpython_specialize/templates/typed_effect_grammar.py",
        project_root / "tools/cpython_specialize/templates/typed_layout_grammar.py",
        project_root / "tools/cpython_specialize/templates/typed_renderer_bindings.py",
        project_root / "tools/cpython_specialize/templates/typed_matcher.py",
        project_root / "tools/cpython_specialize/templates/semantic_atoms.py",
        project_root
        / "tools/cpython_specialize/templates/automatic_semantic_binding.py",
        project_root
        / "tools/cpython_specialize/templates/structural_adapter_synthesis.py",
        project_root
        / "tools/cpython_specialize/templates/direct_adapter_synthesis.py",
        project_root / "tools/cpython_specialize/templates/instantiate.py",
        project_root / "tools/cpython_specialize/templates/artifacts.py",
        project_root / "tools/cpython_specialize/templates/rule_certificates.py",
        project_root / "tools/cpython_specialize/templates/kernel_binding.py",
    )
    rocq_paths = tuple(
        path
        for path in (project_root / "sequential").rglob("*.v")
        if "generated" not in path.parts and "__artifact_" not in path.name
    )
    payload_hash = _sha256_paths(project_root, (*backend_paths, *rocq_paths))
    backend_ids = sorted(
        {template.proof_backend for template in registered_extraction_adapters()}
    )
    return sha256_text(
        canonical_json(
            {"backend_ids": backend_ids, "backend_sources_sha256": payload_hash}
        )
    )


def selected_contracts_hash(plans: Iterable[ProofPlan]) -> str:
    contracts = {
        canonical_json(asdict(contract))
        for plan in plans
        for contract in plan.contracts
    }
    return sha256_text(canonical_json(sorted(contracts)))


@dataclass(frozen=True)
class RunManifest:
    schema_version: int
    run_id: str
    selection_mode: str
    kernel_check_requested: bool
    command_profile: tuple[str, ...]
    source_version: str
    source_commit: str
    source_tracked_dirty: bool | None
    source_analyzer_sha256: str
    project_revision: str
    project_tracked_dirty: bool | None
    proof_implementation_sha256: str
    template_registry_sha256: str
    contract_registry_sha256: str
    semantic_backend_sha256: str
    selected_contracts_sha256: str
    proof_profile_id: str
    proof_profile_sha256: str
    observation_boundary_id: str
    cris_revision: str
    cris_tracked_dirty: bool | None
    rocq_version: str
    python_version: str

    def identity_payload(self) -> dict[str, object]:
        payload = asdict(self)
        del payload["run_id"]
        return payload

    def expected_run_id(self) -> str:
        return sha256_text(canonical_json(self.identity_payload()))

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_run_manifest(
    *,
    cpython_root: Path,
    project_root: Path,
    source_version: str,
    source_commit: str,
    selection_mode: str,
    kernel_check_requested: bool,
    plans: Iterable[ProofPlan],
    compcert_supported_required: bool = False,
    compcert_helper_actions_required: bool = False,
) -> RunManifest:
    cris_root = project_root / "CRIS"
    manifest = RunManifest(
        schema_version=RUN_MANIFEST_SCHEMA_VERSION,
        run_id="",
        selection_mode=selection_mode,
        kernel_check_requested=kernel_check_requested,
        command_profile=(
            "python",
            "-m",
            "tools.cpython_specialize.templates.cli",
            f"--{selection_mode}",
            *(('--kernel-check',) if kernel_check_requested else ()),
            *(
                ('--require-compcert-for-supported',)
                if compcert_supported_required
                else ()
            ),
            *(
                ('--require-compcert-for-helper-actions',)
                if compcert_helper_actions_required
                else ()
            ),
        ),
        source_version=source_version,
        source_commit=source_commit,
        source_tracked_dirty=_git_tracked_dirty(cpython_root),
        source_analyzer_sha256=_analyzer_hash(cpython_root),
        project_revision=_git_revision(project_root),
        project_tracked_dirty=_git_tracked_dirty(project_root),
        proof_implementation_sha256=_implementation_hash(project_root),
        template_registry_sha256=_template_registry_hash(),
        contract_registry_sha256=_contract_registry_hash(project_root),
        semantic_backend_sha256=semantic_backend_hash(project_root),
        selected_contracts_sha256=selected_contracts_hash(plans),
        proof_profile_id=PROOF_PROFILE_ID,
        proof_profile_sha256=sha256_text(
            canonical_json(list(PROFILE_EXCLUSIONS))
        ),
        observation_boundary_id=OBSERVATION_BOUNDARY_ID,
        cris_revision=_git_revision(cris_root),
        cris_tracked_dirty=_git_tracked_dirty(cris_root),
        rocq_version=rocq_version(project_root),
        python_version=sys.version.split()[0],
    )
    return replace(manifest, run_id=manifest.expected_run_id())
