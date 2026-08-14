from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cache_construction import CacheField
from .installations import BranchFact
from .ir import RuntimeEffect
from .source_effect_ir import SourceEvidenceBinding


CALL_KW_CONSTRUCTION_SCHEMA_VERSION = 2
PY_TARGET = "CALL_KW_PY"
BOUND_METHOD_TARGET = "CALL_KW_BOUND_METHOD"
NON_PY_TARGET = "CALL_KW_NON_PY"
TARGETS = (PY_TARGET, BOUND_METHOD_TARGET, NON_PY_TARGET)


@dataclass(frozen=True)
class CallKwTargets:
    python: str
    bound_method: str
    non_python: str


@dataclass(frozen=True)
class InstallationPath:
    target: str
    function: str
    source_line: int
    origin_line: int
    branch_facts: tuple[BranchFact, ...]


@dataclass(frozen=True)
class InstallerEvidence:
    source_file: str
    python_installer: str
    python_installer_line: int
    dispatcher: str
    dispatcher_line: int
    requires_specialization_enabled: bool
    requires_default_vectorcall: bool
    requires_optimized_code: bool
    validates_function_version: bool
    writes_function_version_cache: bool
    distinguishes_bound_method: bool
    non_python_fallback: bool
    paths: tuple[InstallationPath, ...]


@dataclass(frozen=True)
class ExecutionEvidence:
    variant_id: str
    target: str
    source_file: str
    source_line: int
    opcode: int
    family: str
    deopt_target: str
    macro_parts: tuple[str, ...]
    guards: tuple[tuple[str, str, tuple[str, ...]], ...]
    runtime_effects: tuple[RuntimeEffect, ...]
    fast_action_kind: str
    fast_action_uop: str
    fast_inputs: tuple[str, ...]
    fast_outputs: tuple[str, ...]
    trusted_contract: str
    has_recursion_guard: bool


@dataclass(frozen=True)
class GenericRecursionEvidence:
    bytecode_source_file: str
    ceval_macro_source_file: str
    generic_op_line: int
    frame_op_line: int
    recursion_guard_line: int
    push_frame_line: int
    enter_recursive_line: int
    generic_uses_inline_frame_entry: bool
    generic_entry_checks_recursion: bool
    specialized_push_decrements_without_check: bool


@dataclass(frozen=True)
class InvalidationEvidence:
    source_file: str
    clear_function: str
    clear_line: int
    mutators: tuple[str, ...]


@dataclass(frozen=True)
class VerificationResult:
    target: str
    status: str
    theorem: str
    reason: str | None
    missing_source_guard: str | None
    counterexample_theorem: str | None


@dataclass(frozen=True)
class CallKwConstructionReport:
    schema_version: int
    cpython_version: str
    commit: str
    targets: CallKwTargets
    cache_layout_source: str
    cache_layout: tuple[CacheField, ...]
    cache_size: int
    installer: InstallerEvidence
    generic_recursion: GenericRecursionEvidence
    execution: tuple[ExecutionEvidence, ...]
    invalidation: InvalidationEvidence
    verification_results: tuple[VerificationResult, ...]
    remaining_trusted_contracts: tuple[str, ...]
    source_effect_bindings: tuple[SourceEvidenceBinding, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_call_kw_construction_report(
    cpython_root: Path,
) -> CallKwConstructionReport:
    """Build the compatibility aggregate from semantic capability reports."""

    from .call_kw_capability_construction import (
        build_bound_method_call_kw_construction_report,
        build_non_python_call_kw_construction_report,
        build_python_frame_call_kw_construction_report,
        combine_call_kw_capability_reports,
    )

    return combine_call_kw_capability_reports(
        build_python_frame_call_kw_construction_report(cpython_root),
        build_bound_method_call_kw_construction_report(cpython_root),
        build_non_python_call_kw_construction_report(cpython_root),
    )

