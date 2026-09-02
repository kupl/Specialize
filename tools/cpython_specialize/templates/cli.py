from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from ..cache_construction import (
    CacheConstructionError,
    build_cache_construction_report,
)
from ..compcert_bridge import CompCertClightEvidence, CompCertToolchain
from ..compcert_evidence_factory import (
    CompCertEvidenceFactoryError,
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
    compcert_capability,
)
from ..cache_rocq_codegen import (
    CacheConstructionCodegenError,
    generate_cache_construction_capability_rocq,
    generate_cache_construction_rocq,
)
from ..call_capability_construction import (
    build_builtin_fast_call_construction_report,
    build_fixed_purpose_one_arg_call_construction_report,
    build_method_descriptor_call_construction_report,
    build_non_python_general_call_construction_report,
    build_one_arg_builtin_class_call_construction_report,
    build_python_frame_call_construction_report,
    combine_call_capability_reports,
)
from ..call_capability_construction_rocq_codegen import (
    generate_call_capability_compatibility_rocq,
    generate_builtin_fast_call_construction_rocq,
    generate_fixed_purpose_one_arg_call_construction_rocq,
    generate_method_descriptor_call_construction_rocq,
    generate_non_python_general_call_construction_rocq,
    generate_one_arg_builtin_class_call_construction_rocq,
    generate_python_frame_call_construction_rocq,
)
from ..call_purpose_construction import build_call_purpose_construction_report
from ..call_purpose_construction_rocq_codegen import (
    CallPurposeConstructionCodegenError,
    generate_call_purpose_construction_rocq,
)
from ..call_alloc_init_construction import (
    build_call_alloc_init_construction_report,
)
from ..final_rules_construction_rocq_codegen import generate_call_alloc_init_rocq
from ..call_kw_capability_construction import (
    build_bound_method_call_kw_construction_report,
    build_non_python_call_kw_construction_report,
    build_python_frame_call_kw_construction_report,
    combine_call_kw_capability_reports,
)
from ..call_kw_capability_construction_rocq_codegen import (
    CallKwCapabilityCodegenError,
    generate_bound_method_call_kw_construction_rocq,
    generate_call_kw_capability_compatibility_rocq,
    generate_non_python_call_kw_construction_rocq,
    generate_python_frame_call_kw_construction_rocq,
)
from ..call_ex_construction import build_call_ex_construction_report
from ..call_ex_construction_rocq_codegen import (
    CallExConstructionCodegenError,
    generate_call_ex_construction_rocq,
)
from ..control_flow_construction import build_control_flow_construction_report
from ..control_flow_construction_rocq_codegen import (
    ControlFlowConstructionCodegenError,
    generate_control_flow_construction_rocq,
)
from ..extractor import (
    ExtractionError,
    ExtractionSession,
    analyze_cpython,
    cpython_source_identity,
    extract_from_session,
)
from ..installations import build_installation_report
from ..installation_certificates import build_installation_certificate_report
from ..installation_certificate_rocq_codegen import (
    generate_installation_certificate_rocq,
)
from ..load_global_construction import build_load_global_construction_report
from ..load_global_construction_rocq_codegen import (
    LoadGlobalConstructionCodegenError,
    generate_load_global_construction_rocq,
)
from ..load_method_construction import build_load_method_construction_report
from ..load_method_construction_rocq_codegen import (
    LoadMethodConstructionCodegenError,
    generate_load_method_construction_rocq,
)
from ..load_class_construction import build_load_class_construction_report
from ..load_class_construction_rocq_codegen import (
    LoadClassConstructionCodegenError,
    generate_load_class_capability_rocq,
    generate_load_class_construction_rocq,
)
from ..rocq_codegen import CodegenError
from ..send_construction import build_send_construction_report
from ..send_construction_rocq_codegen import (
    SendConstructionCodegenError,
    generate_send_construction_rocq,
)
from ..get_iter_construction import build_get_iter_construction_report
from ..get_iter_construction_rocq_codegen import (
    GetIterConstructionCodegenError,
    generate_get_iter_construction_rocq,
)
from ..for_iter_construction import build_for_iter_construction_report
from ..for_iter_construction_rocq_codegen import (
    ForIterConstructionCodegenError,
    generate_for_iter_construction_rocq,
)
from ..subscript_getitem_construction import (
    build_subscript_getitem_construction_report,
)
from ..subscript_getitem_construction_rocq_codegen import (
    generate_subscript_getitem_construction_rocq,
)
from ..store_attr_construction import build_store_attr_construction_report
from ..store_attr_construction_rocq_codegen import (
    StoreAttrConstructionCodegenError,
    generate_store_attr_construction_rocq,
)
from ..store_subscr_construction import (
    build_store_subscr_construction_report,
)
from ..store_subscr_construction_rocq_codegen import (
    StoreSubscrConstructionCodegenError,
    generate_store_subscr_construction_rocq,
)
from ..contains_op_construction import build_contains_op_construction_report
from ..contains_op_construction_rocq_codegen import (
    ContainsOpConstructionCodegenError,
    generate_contains_op_construction_rocq,
)
from ..compact_long_c_verification import (
    COMPACT_LONG_HELPERS,
    REVIEWED_INT_HELPERS,
    CompactLongCVerificationError,
    CompactLongCVerificationReport,
    build_compact_long_c_verification_report,
)
from ..unicode_add_construction import build_unicode_add_construction_report
from ..unicode_add_construction_rocq_codegen import (
    UnicodeAddConstructionCodegenError,
    generate_unicode_add_construction_rocq,
)
from ..binary_extend_construction import (
    build_binary_extend_construction_report,
)
from ..binary_extend_construction_rocq_codegen import (
    BinaryExtendConstructionCodegenError,
    generate_binary_extend_construction_rocq,
)
from ..to_bool_construction import (
    build_to_bool_always_true_construction_report,
)
from ..to_bool_construction_rocq_codegen import (
    generate_to_bool_always_true_construction_rocq,
)
from ..load_super_attr_construction import (
    build_load_super_attr_construction_report,
)
from ..load_super_attr_construction_rocq_codegen import (
    LoadSuperAttrConstructionCodegenError,
    generate_load_super_attr_construction_rocq,
)
from ..unpack_installation import build_unpack_installation_report
from ..unpack_installation_rocq_codegen import (
    UnpackInstallationCodegenError,
    generate_unpack_installation_rocq,
)
from ..version_invalidation import (
    build_type_invalidation_report,
    build_version_invalidation_report,
)
from ..version_rocq_codegen import generate_version_invalidation_rocq
from ..versioned_property import build_versioned_property_report
from ..versioned_property_rocq_codegen import (
    VersionedPropertyCodegenError,
    generate_versioned_property_capability_rocq,
    generate_versioned_property_rocq,
)
from .instantiate import instantiate_rocq
from .artifacts import artifact_for_plan
from .parameterized_artifacts import (
    ParameterizedArtifactError,
    artifact_identity_for_plan,
    route_rule_artifact,
)
from .discovery import (
    DiscoveryInventory,
    discovered_selection,
    inventory_for,
)
from .evidence import (
    comparison_evidence,
    generic_operation_evidence,
    getitem_construction_evidence,
    load_attr_construction_evidence,
    load_attr_callable_construction_evidence,
    load_attr_method_construction_evidence,
    load_attr_class_construction_evidence,
    store_attr_construction_evidence,
    call_frame_construction_evidence,
    call_non_python_construction_evidence,
    call_builtin_construction_evidence,
    call_method_descriptor_construction_evidence,
    call_fixed_purpose_construction_evidence,
    call_purpose_construction_evidence,
    call_alloc_init_construction_evidence,
    call_extended_construction_evidence,
    control_transfer_construction_evidence,
    load_global_construction_evidence,
    send_construction_evidence,
    get_iter_construction_evidence,
    for_iter_construction_evidence,
    store_subscr_construction_evidence,
    contains_op_construction_evidence,
    unicode_add_construction_evidence,
    binary_extend_construction_evidence,
    always_true_construction_evidence,
    load_super_attr_construction_evidence,
    load_const_construction_evidence,
    truthiness_evidence,
    unpack_sequence_evidence,
    subscript_evidence,
)
from .pipeline import (
    build_proof_plan,
    mark_kernel_failure_region,
    mark_kernel_proved,
)
from .kernel_binding import (
    DEPENDENCY_FILE,
    KernelBindingError,
    mark_compcert_kernel_binding_validated,
    mark_kernel_binding_validated,
)
from .manifest import (
    RunManifest,
    build_run_manifest,
    rocq_version,
    sha256_file,
    sha256_text,
)
from .frozen_mode import (
    FrozenPolicyError,
    frozen_policy_errors,
    provisional_policy_errors,
    reject_provisional_plan,
    target_identity_errors,
)
from .tcb import TCBInventory, build_tcb_inventory, validate_tcb_inventory
from .template_soundness import (
    TemplateSoundnessError,
    template_soundness_report,
    validate_template_soundness_report,
)
from .schema import (
    ExtractionStatus,
    MatchStatus,
    PROOF_PLAN_SCHEMA_VERSION,
    ProofPlan,
    ProofClaimKind,
    ProofStatus,
    TrustStatus,
)
from .run_lock import project_run_lock
from .validation import (
    REPORT_SCHEMA_VERSION,
    ReportValidationError,
    validate_run,
    validate_summary,
)
from .contract_lint import contract_lint_summary
from .witness_validation import (
    FailureWitnessValidationError,
    mark_failure_binding_validated,
)
from .proof_validation import (
    PositiveProofValidationError,
    mark_positive_binding_validated,
)
from .providers import EvidenceProviderStatus
from .capabilities import (
    CALL_ALLOC_INIT_CAPABILITY,
    CALL_BUILTIN_FAST_CAPABILITY,
    CALL_CORE_CAPABILITIES,
    CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
    CALL_METHOD_DESCRIPTOR_CAPABILITY,
    CALL_NON_PYTHON_GENERAL_CAPABILITY,
    CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
    CALL_PYTHON_FRAME_CAPABILITY,
    CALL_PURPOSE_CAPABILITY,
    CALL_KW_BOUND_METHOD_CAPABILITY,
    CALL_KW_CAPABILITIES,
    CALL_KW_NON_PYTHON_CAPABILITY,
    CALL_KW_PYTHON_FRAME_CAPABILITY,
    LOAD_ATTR_CALLABLE_CAPABILITY,
    LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
    LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
    LOAD_ATTR_CALLABLE_SUBCAPABILITIES,
    LOAD_ATTR_CLASS_CAPABILITY,
    LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
    LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
    LOAD_ATTR_CLASS_SUBCAPABILITIES,
    LOAD_ATTR_DIRECT_CAPABILITY,
    LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
    LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
    LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
    LOAD_ATTR_DIRECT_SUBCAPABILITIES,
    LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
    LOAD_ATTR_EVIDENCE_CAPABILITIES,
    LOAD_ATTR_METHOD_CAPABILITY,
    call_capability,
    call_kw_capability,
    call_kw_provider_id,
    call_provider_id,
    load_attr_capability,
    load_attr_evidence_capability,
    load_attr_provider_id,
)


PURE_BINARY_OPCODES = tuple(
    f"BINARY_OP_{operation}_{domain}"
    for domain in ("INT", "FLOAT")
    for operation in ("ADD", "MULTIPLY", "SUBTRACT")
)

COMPACT_LONG_OPCODES = (
    "BINARY_OP_ADD_INT",
    "BINARY_OP_MULTIPLY_INT",
    "BINARY_OP_SUBTRACT_INT",
)


def _compact_long_helpers_in_selection(
    session: ExtractionSession,
    opcodes: tuple[str, ...],
) -> tuple[str, ...]:
    """Select the C verifier from extracted helpers, not opcode spellings.

    CPython 3.14 and 3.16 use the same specialized opcode names, but 3.14
    calls the general ``_PyLong_*`` helpers while 3.16 calls
    ``_PyCompactLong_*``.  Only the latter source shape consumes compact-long
    C-verification receipts.
    """

    candidates = set(opcodes).intersection(COMPACT_LONG_OPCODES)
    return tuple(sorted({
        helper
        for opcode in candidates
        if (
            helper := extract_from_session(session, opcode).fast_action.helper
        ) in COMPACT_LONG_HELPERS
    }))


def _reviewed_int_helpers_in_selection(
    session: ExtractionSession,
    opcodes: tuple[str, ...],
) -> tuple[str, ...]:
    """Find every selected integer helper with source-verification support."""

    candidates = set(opcodes).intersection(COMPACT_LONG_OPCODES)
    return tuple(sorted({
        helper
        for opcode in candidates
        if (
            helper := extract_from_session(session, opcode).fast_action.helper
        ) in REVIEWED_INT_HELPERS
    }))

UNPACK_OPCODES = (
    "UNPACK_SEQUENCE_TUPLE",
    "UNPACK_SEQUENCE_LIST",
    "UNPACK_SEQUENCE_TWO_TUPLE",
)

EXACT_TRUTHINESS_OPCODES = (
    "TO_BOOL_BOOL",
    "TO_BOOL_INT",
    "TO_BOOL_LIST",
    "TO_BOOL_NONE",
    "TO_BOOL_STR",
)

COMPARE_OPCODES = (
    "COMPARE_OP_INT",
    "COMPARE_OP_FLOAT",
    "COMPARE_OP_STR",
)

DIRECT_SUBSCRIPT_OPCODES = (
    "BINARY_OP_SUBSCR_LIST_INT",
    "BINARY_OP_SUBSCR_TUPLE_INT",
    "BINARY_OP_SUBSCR_STR_INT",
    "BINARY_OP_SUBSCR_USTR_INT",
    "BINARY_OP_SUBSCR_DICT",
    "BINARY_OP_SUBSCR_LIST_SLICE",
)

EAGER_PROVIDER_CONSUMERS: dict[str, tuple[str, ...]] = {
    "call-ex-construction": ("CALL_FUNCTION_EX",),
    "comparison-installation": ("COMPARE_OP",),
    "contains-op-construction": ("CONTAINS_OP",),
    "control-flow-construction": ("JUMP_BACKWARD", "RESUME"),
    "for-iter-construction": ("FOR_ITER",),
    "get-iter-construction": ("GET_ITER",),
    "load-global-construction": ("LOAD_GLOBAL",),
    "load-super-attr-construction": ("LOAD_SUPER_ATTR",),
    "send-construction": ("SEND",),
    "store-attr-construction": ("STORE_ATTR",),
    "store-subscr-construction": ("STORE_SUBSCR",),
    "unpack-installation": ("UNPACK_SEQUENCE",),
}

def _render_json(data: object) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def _check_or_write(path: Path, content: str, check: bool) -> bool:
    if check:
        try:
            existing = path.read_text()
        except FileNotFoundError:
            print(f"missing generated file: {path}", file=sys.stderr)
            return False
        if existing != content:
            print(f"stale generated file: {path}", file=sys.stderr)
            return False
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if path.read_text() == content:
            return True
    except FileNotFoundError:
        pass
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(content)
    os.replace(temporary, path)
    return True


def _revision_isolated_outputs(
    auxiliary_outputs: list[tuple[Path, str]],
    rocq_outputs: list[tuple[Path, str]],
) -> bool:
    """Reject an isolated proof closure that uses a shared auxiliary module.

    Routed proof outputs contain content-addressed copies of every auxiliary
    module they use.  Held-out runs may preserve the canonical auxiliary
    slots, but only after this fail-closed check proves that none of the
    routed sources still names one of those slots.
    """

    canonical_modules = {
        path.stem for path, _ in auxiliary_outputs if path.suffix == ".v"
    }
    violations: list[str] = []
    for path, source in rocq_outputs:
        for module in canonical_modules:
            if re.search(rf"\b{re.escape(module)}\b", source) is not None:
                violations.append(f"{path}: {module}")
    if violations:
        for violation in violations:
            print(
                "revision-isolated output retains canonical auxiliary: "
                + violation,
                file=sys.stderr,
            )
        return False
    return True


def _emit_run_failure(
    args: argparse.Namespace,
    *,
    stage: str,
    error: BaseException,
    selection_mode: str,
    session: ExtractionSession | None = None,
    provider_id: str | None = None,
    diagnostic_source: str | None = None,
) -> None:
    """Emit child-process evidence for a failure before rule reporting.

    The evaluation wrapper adds freeze identity and the final content-addressed
    evaluation id.  This child artifact carries the exception and source-stage
    facts that would otherwise be lost across the process boundary.
    """

    source_identity_error: str | None = None
    if session is not None:
        source_version, source_commit = session.cpython_version, session.commit
    else:
        try:
            source_version, source_commit = cpython_source_identity(
                args.cpython_root
            )
        except (ExtractionError, OSError, subprocess.SubprocessError) as identity_error:
            source_version, source_commit = "", ""
            source_identity_error = (
                f"{type(identity_error).__name__}: {identity_error}"
            )
    payload = {
        "schema_version": 1,
        "status": "pipeline-failure",
        "stage": stage,
        "provider_id": provider_id,
        "exception_type": type(error).__name__,
        "diagnostic": str(error),
        "diagnostic_source": diagnostic_source,
        "selection_mode": selection_mode,
        "source_version": source_version,
        "source_commit": source_commit,
        "source_identity_error": source_identity_error,
    }
    if args.run_failure_out is not None:
        args.run_failure_out.parent.mkdir(parents=True, exist_ok=True)
        args.run_failure_out.write_text(_render_json(payload))
    print(
        f"run-level pipeline failure at {stage}: "
        f"{type(error).__name__}: {error}",
        file=sys.stderr,
    )


def _failed_extraction(opcode: str, diagnostic: str) -> ProofPlan:
    return ProofPlan(
        schema_version=PROOF_PLAN_SCHEMA_VERSION,
        opcode=opcode,
        opcode_number=0,
        source_version="",
        source_commit="",
        source_file="",
        source_line=0,
        nsir_fingerprint="",
        template_id=None,
        template_bindings=(),
        extraction_status=ExtractionStatus.FAILURE,
        match_status=MatchStatus.NOT_RUN,
        proof_status=ProofStatus.NOT_RUN,
        trust_status=TrustStatus.NOT_APPLICABLE,
        obligations=(),
        contracts=(),
        profile_exclusions=(),
        source_evidence=(),
        diagnostics=(diagnostic,),
        rocq_backend=None,
        generated_rocq=None,
        kernel_artifact=None,
        shadow_status="not-run",
    )


def _record_provider_failure(
    failures: dict[str, tuple[str, str]],
    statuses: dict[str, EvidenceProviderStatus],
    *,
    provider_id: str,
    consumer_families: tuple[str, ...],
    error: BaseException,
) -> None:
    """Record a construction failure only for the structural consumers.

    Construction providers are auxiliary evidence extractors.  A version
    drift in one provider must not turn unrelated specialization families
    into extraction failures.  The family keys come from CPython's analyzer,
    not from opcode-name dispatch.
    """

    diagnostic = (
        f"evidence provider {provider_id} failed: "
        f"{type(error).__name__}: {error}"
    )
    statuses[provider_id] = EvidenceProviderStatus.failed(
        provider_id, consumer_families, error
    )
    for family in consumer_families:
        failures[family] = (provider_id, diagnostic)


def _record_capability_provider_failure(
    failures: dict[str, tuple[str, str]],
    statuses: dict[str, EvidenceProviderStatus],
    *,
    provider_id: str,
    consumer_family: str,
    consumer_capability: str,
    error: BaseException,
) -> None:
    """Record a failure for one source-derived capability, not its family."""

    diagnostic = (
        f"evidence provider {provider_id} failed: "
        f"{type(error).__name__}: {error}"
    )
    statuses[provider_id] = EvidenceProviderStatus.failed(
        provider_id,
        (consumer_family,),
        error,
        consumer_capabilities=(consumer_capability,),
    )
    failures.setdefault(consumer_capability, (provider_id, diagnostic))


def _record_capabilities_provider_failure(
    failures: dict[str, tuple[str, str]],
    statuses: dict[str, EvidenceProviderStatus],
    *,
    provider_id: str,
    consumer_family: str,
    consumer_capabilities: tuple[str, ...],
    error: BaseException,
) -> None:
    """Record one prerequisite against exactly the capabilities that use it."""

    diagnostic = (
        f"evidence provider {provider_id} failed: "
        f"{type(error).__name__}: {error}"
    )
    statuses[provider_id] = EvidenceProviderStatus.failed(
        provider_id,
        (consumer_family,),
        error,
        consumer_capabilities=consumer_capabilities,
    )
    for capability in consumer_capabilities:
        failures.setdefault(capability, (provider_id, diagnostic))


def _record_provider_success(
    statuses: dict[str, EvidenceProviderStatus],
    *,
    provider_id: str,
    consumer_families: tuple[str, ...],
    consumer_capabilities: tuple[str, ...] = ("family-wide",),
) -> None:
    statuses[provider_id] = EvidenceProviderStatus.passed(
        provider_id,
        consumer_families,
        consumer_capabilities=consumer_capabilities,
    )


def _summary(
    plans: list[ProofPlan],
    discovery: DiscoveryInventory,
    run_manifest: RunManifest,
    tcb_inventory: TCBInventory,
    soundness_report: dict[str, object],
    provider_statuses: tuple[EvidenceProviderStatus, ...],
    c_helper_verification: CompactLongCVerificationReport | None,
) -> dict[str, object]:
    def counts(attribute: str) -> dict[str, int]:
        values = Counter(str(getattr(plan, attribute)) for plan in plans)
        return dict(sorted(values.items()))

    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "run_manifest": run_manifest.to_dict(),
        "tcb_inventory": tcb_inventory.to_dict(),
        "template_soundness": soundness_report,
        "evidence_providers": [
            status.to_dict() for status in provider_statuses
        ],
        "c_helper_verification": (
            None
            if c_helper_verification is None
            else c_helper_verification.to_dict()
        ),
        "discovery": discovery.to_dict(),
        "total": len(plans),
        "extraction_status": counts("extraction_status"),
        "match_status": counts("match_status"),
        "proof_status": counts("proof_status"),
        "trust_status": counts("trust_status"),
        "contract_lint": contract_lint_summary(plans),
        "false_acceptance_policy": "fail-closed",
        "plans": [plan.to_dict() for plan in plans],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extract, structurally match, instantiate, and kernel-check "
            "CPython specialization proof templates."
        )
    )
    parser.add_argument("--cpython-root", required=True, type=Path)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument(
        "--all-discovered",
        action="store_true",
        help=(
            "discover every specialization from CPython source and classify "
            "each one without requiring every rule to be currently supported"
        ),
    )
    selection.add_argument(
        "--all-supported",
        action="store_true",
        help=(
            "discover every source specialization and strictly prove the "
            "subset selected by a unique structural template match"
        ),
    )
    selection.add_argument("--all-pure-binary", action="store_true")
    selection.add_argument("--all-unpack", action="store_true")
    selection.add_argument("--all-truthiness", action="store_true")
    selection.add_argument("--all-comparison", action="store_true")
    selection.add_argument("--all-direct-subscript", action="store_true")
    selection.add_argument("--opcode", action="append")
    parser.add_argument("--proof-plan-out", required=True, type=Path)
    parser.add_argument("--report-out", required=True, type=Path)
    parser.add_argument(
        "--run-manifest-out",
        type=Path,
        help="optional standalone copy of the deterministic run manifest",
    )
    parser.add_argument(
        "--tcb-inventory-out",
        type=Path,
        help="optional deterministic trusted-computing-base inventory",
    )
    parser.add_argument(
        "--rocq-root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="repository root receiving generated Rocq modules",
    )
    parser.add_argument(
        "--kernel-check",
        action="store_true",
        help="compile the generated final CRIS proof targets before reporting proved",
    )
    parser.add_argument(
        "--skip-compact-long-c-verification",
        action="store_true",
        help=(
            "skip source verification of compact and legacy integer helpers"
        ),
    )
    parser.add_argument(
        "--compcert-clightgen",
        type=Path,
        default=(
            None
            if not os.environ.get("COMPCERT_CLIGHTGEN")
            else Path(os.environ["COMPCERT_CLIGHTGEN"])
        ),
        help=(
            "enable automatic per-rule CompCert evidence with this "
            "clightgen executable (defaults to COMPCERT_CLIGHTGEN)"
        ),
    )
    parser.add_argument(
        "--compcert-coqc",
        type=Path,
        default=(
            None
            if not os.environ.get("COMPCERT_COQC")
            else Path(os.environ["COMPCERT_COQC"])
        ),
        help=(
            "Rocq compiler paired with --compcert-clightgen (defaults to "
            "COMPCERT_COQC)"
        ),
    )
    parser.add_argument(
        "--compcert-evidence-out",
        type=Path,
        help=(
            "directory for content-bound per-rule C/Clight evidence; defaults "
            "next to --report-out"
        ),
    )
    parser.add_argument(
        "--require-compcert-for-supported",
        action="store_true",
        help=(
            "fail closed instead of using a reviewed action/helper contract "
            "when a supported source shape lacks CompCert evidence"
        ),
    )
    parser.add_argument(
        "--require-compcert-for-helper-actions",
        action="store_true",
        help=(
            "fail closed unless every selected RuleIR action with an extracted "
            "C helper receives CompCert-derived evidence; never use a reviewed "
            "helper contract for such an action"
        ),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if generated Rocq, ProofPlan, or report artifacts differ",
    )
    parser.add_argument(
        "--preserve-canonical-auxiliaries",
        action="store_true",
        help=(
            "leave revision-shared source-derived auxiliary outputs untouched; "
            "fail unless routed proof outputs use only content-addressed copies"
        ),
    )
    parser.add_argument(
        "--frozen-policy",
        type=Path,
        help=(
            "immutable registry/contract/backend allowlist; reject new semantic "
            "schemas before Rocq generation"
        ),
    )
    parser.add_argument(
        "--run-failure-out",
        type=Path,
        help=(
            "optional child-process failure evidence when the pipeline exits "
            "before it can produce a rule report"
        ),
    )
    return parser


def _compcert_proof_kwargs(
    evidence: CompCertClightEvidence | None,
) -> dict[str, object]:
    if evidence is None:
        return {}
    return {"compcert_evidence": evidence, "helper_contracts": ()}


def _clear_stale_run_failure(args: argparse.Namespace) -> bool:
    """Remove failure evidence left by an earlier pipeline invocation.

    ``--run-failure-out`` describes the current invocation, so retaining an
    older payload when this run reaches a report (or exits through a path that
    has no run-level failure payload) makes the audit directory internally
    inconsistent.  Clear it under the project run lock before doing any work;
    a later call to ``_emit_run_failure`` will recreate it when appropriate.
    """

    if args.run_failure_out is None:
        return True
    try:
        args.run_failure_out.unlink(missing_ok=True)
    except OSError as error:
        print(
            f"cannot clear stale run failure artifact: {error}",
            file=sys.stderr,
        )
        return False
    return True


def _main_unlocked(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not _clear_stale_run_failure(args):
        return 2
    frozen_policy: dict[str, object] | None = None
    if args.frozen_policy is not None:
        try:
            value = json.loads(args.frozen_policy.read_text())
        except (OSError, json.JSONDecodeError) as error:
            print(f"cannot read frozen policy: {error}", file=sys.stderr)
            return 2
        if not isinstance(value, dict):
            print("frozen policy must be a JSON object", file=sys.stderr)
            return 2
        frozen_policy = value
        policy_errors = frozen_policy_errors(value, project_root=args.rocq_root)
        if policy_errors:
            print("frozen policy validation failed:", file=sys.stderr)
            for error in policy_errors:
                print(error, file=sys.stderr)
            return 2
    if args.all_discovered:
        selection_mode = "all-discovered"
        opcodes: tuple[str, ...] = ()
    elif args.all_supported:
        selection_mode = "all-supported"
        opcodes = ()
    elif args.all_pure_binary:
        selection_mode = "all-pure-binary"
        opcodes = PURE_BINARY_OPCODES
    elif args.all_unpack:
        selection_mode = "all-unpack"
        opcodes = UNPACK_OPCODES
    elif args.all_truthiness:
        selection_mode = "all-truthiness"
        opcodes = EXACT_TRUTHINESS_OPCODES
    elif args.all_comparison:
        selection_mode = "all-comparison"
        opcodes = COMPARE_OPCODES
    elif args.all_direct_subscript:
        selection_mode = "all-direct-subscript"
        opcodes = DIRECT_SUBSCRIPT_OPCODES
    else:
        selection_mode = "explicit-opcode"
        opcodes = tuple(args.opcode)
    plans: list[ProofPlan] = []
    rocq_outputs: list[tuple[Path, str]] = []
    auxiliary_outputs: list[tuple[Path, str]] = []
    artifact_owners: dict[str, str] = {}
    provider_status_by_id: dict[str, EvidenceProviderStatus] = {}
    compact_long_c_verification: CompactLongCVerificationReport | None = None
    compcert_toolchain: CompCertToolchain | None = None
    compcert_evidence_by_rule: dict[str, CompCertClightEvidence] = {}
    compcert_requirement_failures: set[str] = set()
    if (args.compcert_clightgen is None) != (args.compcert_coqc is None):
        print(
            "--compcert-clightgen and --compcert-coqc must be supplied together",
            file=sys.stderr,
        )
        return 2
    if (
        args.require_compcert_for_supported
        or args.require_compcert_for_helper_actions
    ) and args.compcert_clightgen is None:
        print(
            "the requested CompCert requirement needs a CompCert toolchain",
            file=sys.stderr,
        )
        return 2
    if args.compcert_clightgen is not None:
        try:
            compcert_toolchain = CompCertToolchain.discover(
                clightgen=args.compcert_clightgen,
                coqc=args.compcert_coqc,
            )
        except (OSError, ValueError) as error:
            print(f"cannot initialize CompCert evidence: {error}", file=sys.stderr)
            return 2
    compcert_output = (
        args.compcert_evidence_out
        if args.compcert_evidence_out is not None
        else args.rocq_root
        / "tools/cpython_specialize/compcert/inventory"
    ).resolve()
    if compcert_toolchain is not None:
        try:
            compcert_output.relative_to(args.rocq_root.resolve())
        except ValueError:
            print(
                "--compcert-evidence-out must be inside --rocq-root so its "
                "kernel artifacts can be bound into the inventory",
                file=sys.stderr,
            )
            return 2
    try:
        session = analyze_cpython(args.cpython_root)
    except (ExtractionError, OSError, subprocess.SubprocessError) as error:
        _emit_run_failure(
            args,
            stage="source-discovery",
            error=error,
            selection_mode=selection_mode,
            diagnostic_source="extractor.analyze_cpython",
        )
        return 2
    else:
        if frozen_policy is not None:
            target_errors = target_identity_errors(
                frozen_policy,
                source_version=session.cpython_version,
                source_commit=session.commit,
            )
            if target_errors:
                error = FrozenPolicyError("; ".join(target_errors))
                _emit_run_failure(
                    args,
                    stage="frozen-target-identity",
                    error=error,
                    selection_mode=selection_mode,
                    session=session,
                    diagnostic_source="templates.frozen_mode.target_identity_errors",
                )
                return 2
        if args.all_discovered or args.all_supported:
            opcodes = discovered_selection(session)
        selected_families = {
            session.analysis.instructions[opcode].family.name
            for opcode in opcodes
            if session.analysis.instructions[opcode].family is not None
        }
        selected_integer_helpers = _reviewed_int_helpers_in_selection(
            session, opcodes
        )
        if (
            selected_integer_helpers
            and not args.skip_compact_long_c_verification
        ):
            try:
                compact_long_c_verification = (
                    build_compact_long_c_verification_report(
                        args.cpython_root,
                        Path(__file__).resolve().parents[3],
                        selected_integer_helpers,
                    )
                )
            except (CompactLongCVerificationError, OSError) as error:
                _emit_run_failure(
                    args,
                    stage="integer-helper-c-verification",
                    error=error,
                    selection_mode=selection_mode,
                    session=session,
                    provider_id="integer-helper-c-verification",
                    diagnostic_source=(
                        "compact_long_c_verification."
                        "build_compact_long_c_verification_report"
                    ),
                )
                return 2
            _record_provider_success(
                provider_status_by_id,
                provider_id="integer-helper-c-verification",
                consumer_families=("BINARY_OP",),
                consumer_capabilities=(
                    "compact-arithmetic",
                    "legacy-long-dispatch",
                ),
            )
        selected_call_capabilities: set[str] = set()
        selected_call_kw_capabilities: set[str] = set()
        selected_load_attr_capabilities: set[str] = set()
        for opcode in opcodes:
            instruction = session.analysis.instructions[opcode]
            if (
                instruction.family is None
                or instruction.family.name
                not in {"CALL", "CALL_KW", "LOAD_ATTR"}
            ):
                continue
            try:
                selected_call_rule = extract_from_session(session, opcode)
            except (ExtractionError, KeyError, ValueError):
                # Rule-local extraction below owns the diagnostic.  Eagerly
                # enabling every CALL provider here would reintroduce the
                # family-wide failure coupling this capability split removes.
                continue
            if selected_call_rule.family == "LOAD_ATTR":
                selected_load_attr_capability = (
                    load_attr_evidence_capability(selected_call_rule)
                )
                if selected_load_attr_capability is not None:
                    selected_load_attr_capabilities.add(
                        selected_load_attr_capability
                    )
            elif selected_call_rule.family == "CALL":
                selected_call_capability = call_capability(selected_call_rule)
                if selected_call_capability is not None:
                    selected_call_capabilities.add(selected_call_capability)
            else:
                selected_call_kw_capability = call_kw_capability(
                    selected_call_rule
                )
                if selected_call_kw_capability is not None:
                    selected_call_kw_capabilities.add(
                        selected_call_kw_capability
                    )
        provider_failures: dict[str, tuple[str, str]] = {}
        capability_provider_failures: dict[str, tuple[str, str]] = {}
        try:
            installation_report = build_installation_report(args.cpython_root)
        except (ExtractionError, OSError, subprocess.SubprocessError) as error:
            _emit_run_failure(
                args,
                stage="installation-analysis",
                error=error,
                selection_mode=selection_mode,
                session=session,
                provider_id="installation-analysis",
                diagnostic_source="installations.build_installation_report",
            )
            return 2
        _record_provider_success(
            provider_status_by_id,
            provider_id="installation-analysis",
            consumer_families=tuple(selected_families),
        )
        unpack_report = None
        load_global_report = None
        load_attr_report = None
        load_attr_reports: dict[str, object] = {}
        load_attr_callable_report = None
        load_attr_callable_reports: dict[str, object] = {}
        load_attr_method_report = None
        load_attr_class_report = None
        load_attr_class_reports: dict[str, object] = {}
        store_attr_report = None
        call_core_reports: dict[str, object] = {}
        call_purpose_report = None
        call_alloc_init_report = None
        call_kw_reports: dict[str, object] = {}
        call_ex_report = None
        control_flow_report = None
        send_report = None
        get_iter_report = None
        for_iter_report = None
        store_subscr_report = None
        contains_op_report = None
        unicode_add_report = None
        binary_extend_report = None
        to_bool_always_true_report = None
        load_super_attr_report = None
        type_invalidation_report = None
        version_invalidation_report = None
        if (
            installation_report is not None
            and selected_families.intersection({"JUMP_BACKWARD", "RESUME"})
        ):
            try:
                control_flow_report = build_control_flow_construction_report(
                    args.cpython_root
                )
                control_flow_certificate = (
                    generate_control_flow_construction_rocq(
                        control_flow_report
                    )
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                ControlFlowConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="control-flow-construction",
                    consumer_families=("JUMP_BACKWARD", "RESUME"),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315ControlFlowConstruction.json",
                            _render_json(control_flow_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_control_flow/generated/ControlFlowConstructionExtracted.v",
                            control_flow_certificate,
                        ),
                    )
                )
        if installation_report is not None and "SEND" in selected_families:
            try:
                send_report = build_send_construction_report(args.cpython_root)
                send_certificate = generate_send_construction_rocq(send_report)
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                SendConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="send-construction",
                    consumer_families=("SEND",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315SendConstruction.json",
                            _render_json(send_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_send/generated/SendConstructionExtracted.v",
                            send_certificate,
                        ),
                    )
                )
        if installation_report is not None and "GET_ITER" in selected_families:
            try:
                get_iter_report = build_get_iter_construction_report(
                    args.cpython_root
                )
                get_iter_certificate = generate_get_iter_construction_rocq(
                    get_iter_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                GetIterConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="get-iter-construction",
                    consumer_families=("GET_ITER",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315GetIterConstruction.json",
                            _render_json(get_iter_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_get_iter/generated/GetIterConstructionExtracted.v",
                            get_iter_certificate,
                        ),
                    )
                )
        if installation_report is not None and "FOR_ITER" in selected_families:
            try:
                for_iter_report = build_for_iter_construction_report(
                    args.cpython_root
                )
                for_iter_certificate = generate_for_iter_construction_rocq(
                    for_iter_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                ForIterConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="for-iter-construction",
                    consumer_families=("FOR_ITER",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315ForIterConstruction.json",
                            _render_json(for_iter_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_for_iter/generated/ForIterConstructionExtracted.v",
                            for_iter_certificate,
                        ),
                    )
                )
        if installation_report is not None and "STORE_SUBSCR" in selected_families:
            try:
                store_subscr_report = build_store_subscr_construction_report(
                    args.cpython_root
                )
                store_subscr_certificate = (
                    generate_store_subscr_construction_rocq(
                        store_subscr_report
                    )
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                StoreSubscrConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="store-subscr-construction",
                    consumer_families=("STORE_SUBSCR",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315StoreSubscrConstruction.json",
                            _render_json(store_subscr_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_store_subscr/generated/StoreSubscrConstructionExtracted.v",
                            store_subscr_certificate,
                        ),
                    )
                )
        if installation_report is not None and "CONTAINS_OP" in selected_families:
            try:
                contains_op_report = build_contains_op_construction_report(
                    args.cpython_root
                )
                contains_op_certificate = generate_contains_op_construction_rocq(
                    contains_op_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                ContainsOpConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="contains-op-construction",
                    consumer_families=("CONTAINS_OP",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315ContainsOpConstruction.json",
                            _render_json(contains_op_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_contains_op/generated/ContainsOpConstructionExtracted.v",
                            contains_op_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "UNPACK_SEQUENCE" in selected_families
        ):
            try:
                unpack_report = build_unpack_installation_report(
                    args.cpython_root
                )
                unpack_certificate = generate_unpack_installation_rocq(
                    unpack_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                UnpackInstallationCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="unpack-installation",
                    consumer_families=("UNPACK_SEQUENCE",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315UnpackInstallation.json",
                            _render_json(unpack_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_unpack_tuple/generated/UnpackInstallationExtracted.v",
                            unpack_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "LOAD_ATTR" in selected_families
        ):
            load_attr_consumers = tuple(
                sorted(selected_load_attr_capabilities)
            ) or LOAD_ATTR_EVIDENCE_CAPABILITIES
            try:
                type_invalidation_report = build_type_invalidation_report(
                    args.cpython_root
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
            ) as error:
                _record_capabilities_provider_failure(
                    capability_provider_failures,
                    provider_status_by_id,
                    provider_id="load-attr-type-invalidation",
                    consumer_family="LOAD_ATTR",
                    consumer_capabilities=load_attr_consumers,
                    error=error,
                )
            else:
                _record_provider_success(
                    provider_status_by_id,
                    provider_id="load-attr-type-invalidation",
                    consumer_families=("LOAD_ATTR",),
                    consumer_capabilities=load_attr_consumers,
                )
                auxiliary_outputs.append(
                    (
                        args.rocq_root
                        / "tools/cpython_specialize/generated/CPython315TypeInvalidation.json",
                        _render_json(type_invalidation_report.to_dict()),
                    )
                )

            callable_consumers = tuple(
                sorted(
                    selected_load_attr_capabilities.intersection(
                        LOAD_ATTR_CALLABLE_SUBCAPABILITIES
                    )
                )
            )
            if callable_consumers:
                try:
                    version_invalidation_report = (
                        build_version_invalidation_report(args.cpython_root)
                    )
                    version_invalidation_certificate = (
                        generate_version_invalidation_rocq(
                            version_invalidation_report
                        )
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                ) as error:
                    _record_capabilities_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id="load-attr-function-invalidation",
                        consumer_family="LOAD_ATTR",
                        consumer_capabilities=callable_consumers,
                        error=error,
                    )
                else:
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id="load-attr-function-invalidation",
                        consumer_families=("LOAD_ATTR",),
                        consumer_capabilities=callable_consumers,
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated/CPython315VersionInvalidation.json",
                                _render_json(version_invalidation_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_load_attr_callable/generated/LoadAttrVersionInvalidationExtracted.v",
                                version_invalidation_certificate,
                            ),
                        )
                    )

            direct_specs = (
                (
                    LOAD_ATTR_DIRECT_INSTANCE_VALUE_CAPABILITY,
                    "inline-values",
                    "CPython315LoadAttrInstanceValueConstruction.json",
                    "LoadAttrInstanceValueConstructionExtracted.v",
                ),
                (
                    LOAD_ATTR_DIRECT_SLOT_CAPABILITY,
                    "object-slot",
                    "CPython315LoadAttrSlotConstruction.json",
                    "LoadAttrSlotConstructionExtracted.v",
                ),
                (
                    LOAD_ATTR_DIRECT_WITH_HINT_CAPABILITY,
                    "materialized-dict-hint",
                    "CPython315LoadAttrWithHintConstruction.json",
                    "LoadAttrWithHintConstructionExtracted.v",
                ),
                (
                    LOAD_ATTR_DIRECT_MODULE_CAPABILITY,
                    "module-dict",
                    "CPython315LoadAttrModuleConstruction.json",
                    "LoadAttrModuleConstructionExtracted.v",
                ),
            )
            for capability, group, report_name, rocq_name in direct_specs:
                if capability not in selected_load_attr_capabilities:
                    continue
                try:
                    capability_report = build_versioned_property_report(
                        args.cpython_root, construction_groups=(group,)
                    )
                    capability_certificate = (
                        generate_versioned_property_capability_rocq(
                            capability_report
                        )
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    VersionedPropertyCodegenError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_family="LOAD_ATTR",
                        consumer_capability=capability,
                        error=error,
                    )
                else:
                    load_attr_reports[capability] = capability_report
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_families=("LOAD_ATTR",),
                        consumer_capabilities=(capability,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated"
                                / report_name,
                                _render_json(capability_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_load_attr/generated"
                                / rocq_name,
                                capability_certificate,
                            ),
                        )
                    )

            callable_specs = (
                (
                    LOAD_ATTR_CALLABLE_PROPERTY_CAPABILITY,
                    "PROPERTY",
                    "CPython315LoadAttrPropertyConstruction.json",
                    "LoadAttrPropertyConstructionExtracted.v",
                ),
                (
                    LOAD_ATTR_CALLABLE_GETATTRIBUTE_CAPABILITY,
                    "GETATTRIBUTE_IS_PYTHON_FUNCTION",
                    "CPython315LoadAttrGetAttributeConstruction.json",
                    "LoadAttrGetAttributeConstructionExtracted.v",
                ),
            )
            for capability, descriptor_case, report_name, rocq_name in callable_specs:
                if capability not in selected_load_attr_capabilities:
                    continue
                try:
                    capability_report = build_cache_construction_report(
                        args.cpython_root,
                        descriptor_cases=(descriptor_case,),
                    )
                    capability_certificate = (
                        generate_cache_construction_capability_rocq(
                            capability_report
                        )
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    CacheConstructionCodegenError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_family="LOAD_ATTR",
                        consumer_capability=capability,
                        error=error,
                    )
                else:
                    load_attr_callable_reports[capability] = capability_report
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_families=("LOAD_ATTR",),
                        consumer_capabilities=(capability,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated"
                                / report_name,
                                _render_json(capability_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_load_attr_callable/generated"
                                / rocq_name,
                                capability_certificate,
                            ),
                        )
                    )

            if LOAD_ATTR_METHOD_CAPABILITY in selected_load_attr_capabilities:
                try:
                    load_attr_method_report = (
                        build_load_method_construction_report(args.cpython_root)
                    )
                    load_attr_method_certificate = (
                        generate_load_method_construction_rocq(
                            load_attr_method_report
                        )
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    LoadMethodConstructionCodegenError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(
                            LOAD_ATTR_METHOD_CAPABILITY
                        ),
                        consumer_family="LOAD_ATTR",
                        consumer_capability=LOAD_ATTR_METHOD_CAPABILITY,
                        error=error,
                    )
                else:
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(
                            LOAD_ATTR_METHOD_CAPABILITY
                        ),
                        consumer_families=("LOAD_ATTR",),
                        consumer_capabilities=(LOAD_ATTR_METHOD_CAPABILITY,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated/CPython315LoadMethodConstruction.json",
                                _render_json(load_attr_method_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_load_attr/generated/LoadAttrMethodConstructionExtracted.v",
                                load_attr_method_certificate,
                            ),
                        )
                    )

            class_specs = (
                (
                    LOAD_ATTR_CLASS_IMMUTABLE_CAPABILITY,
                    False,
                    "CPython315LoadAttrClassImmutableConstruction.json",
                    "LoadAttrClassImmutableConstructionExtracted.v",
                ),
                (
                    LOAD_ATTR_CLASS_METACLASS_CAPABILITY,
                    True,
                    "CPython315LoadAttrClassMetaclassConstruction.json",
                    "LoadAttrClassMetaclassConstructionExtracted.v",
                ),
            )
            for capability, metaclass_check, report_name, rocq_name in class_specs:
                if capability not in selected_load_attr_capabilities:
                    continue
                try:
                    capability_report = build_load_class_construction_report(
                        args.cpython_root,
                        metaclass_checks=(metaclass_check,),
                    )
                    capability_certificate = generate_load_class_capability_rocq(
                        capability_report
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    LoadClassConstructionCodegenError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_family="LOAD_ATTR",
                        consumer_capability=capability,
                        error=error,
                    )
                else:
                    load_attr_class_reports[capability] = capability_report
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=load_attr_provider_id(capability),
                        consumer_families=("LOAD_ATTR",),
                        consumer_capabilities=(capability,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated"
                                / report_name,
                                _render_json(capability_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_load_attr/generated"
                                / rocq_name,
                                capability_certificate,
                            ),
                        )
                    )

            if set(LOAD_ATTR_DIRECT_SUBCAPABILITIES) <= set(load_attr_reports):
                load_attr_report = build_versioned_property_report(args.cpython_root)
                load_attr_certificate = generate_versioned_property_rocq(
                    load_attr_report
                )
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315VersionedProperty.json",
                            _render_json(load_attr_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_load_attr/generated/LoadAttrVersionedPropertyConstructionExtracted.v",
                            load_attr_certificate,
                        ),
                    )
                )
            if set(LOAD_ATTR_CALLABLE_SUBCAPABILITIES) <= set(
                load_attr_callable_reports
            ):
                load_attr_callable_report = build_cache_construction_report(
                    args.cpython_root
                )
                load_attr_callable_certificate = generate_cache_construction_rocq(
                    load_attr_callable_report
                )
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315LoadAttrCacheConstruction.json",
                            _render_json(load_attr_callable_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_load_attr_callable/generated/LoadAttrCallableConstructionExtracted.v",
                            load_attr_callable_certificate,
                        ),
                    )
                )
            if set(LOAD_ATTR_CLASS_SUBCAPABILITIES) <= set(
                load_attr_class_reports
            ):
                load_attr_class_report = build_load_class_construction_report(
                    args.cpython_root
                )
                load_attr_class_certificate = generate_load_class_construction_rocq(
                    load_attr_class_report
                )
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315LoadClassConstruction.json",
                            _render_json(load_attr_class_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_load_attr/generated/LoadAttrClassConstructionExtracted.v",
                            load_attr_class_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "STORE_ATTR" in selected_families
        ):
            try:
                store_attr_report = build_store_attr_construction_report(
                    args.cpython_root
                )
                store_attr_certificate = generate_store_attr_construction_rocq(
                    store_attr_report
                )
                if version_invalidation_report is None:
                    version_invalidation_report = build_version_invalidation_report(
                        args.cpython_root
                    )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                StoreAttrConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="store-attr-construction",
                    consumer_families=("STORE_ATTR",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315StoreAttrConstruction.json",
                            _render_json(store_attr_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_store_attr/generated/StoreAttrConstructionExtracted.v",
                            store_attr_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "CALL" in selected_families
        ):
            call_core_provider_specs = (
                (
                    CALL_PYTHON_FRAME_CAPABILITY,
                    build_python_frame_call_construction_report,
                    generate_python_frame_call_construction_rocq,
                    "CPython315CallPythonFrameConstruction.json",
                    "CallPythonFrameConstructionExtracted.v",
                ),
                (
                    CALL_NON_PYTHON_GENERAL_CAPABILITY,
                    build_non_python_general_call_construction_report,
                    generate_non_python_general_call_construction_rocq,
                    "CPython315CallNonPythonGeneralConstruction.json",
                    "CallNonPythonGeneralConstructionExtracted.v",
                ),
                (
                    CALL_BUILTIN_FAST_CAPABILITY,
                    build_builtin_fast_call_construction_report,
                    generate_builtin_fast_call_construction_rocq,
                    "CPython315CallBuiltinFastConstruction.json",
                    "CallBuiltinFastConstructionExtracted.v",
                ),
                (
                    CALL_METHOD_DESCRIPTOR_CAPABILITY,
                    build_method_descriptor_call_construction_report,
                    generate_method_descriptor_call_construction_rocq,
                    "CPython315CallMethodDescriptorConstruction.json",
                    "CallMethodDescriptorConstructionExtracted.v",
                ),
                (
                    CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY,
                    build_one_arg_builtin_class_call_construction_report,
                    generate_one_arg_builtin_class_call_construction_rocq,
                    "CPython315CallOneArgBuiltinClassConstruction.json",
                    "CallOneArgBuiltinClassConstructionExtracted.v",
                ),
                (
                    CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY,
                    build_fixed_purpose_one_arg_call_construction_report,
                    generate_fixed_purpose_one_arg_call_construction_rocq,
                    "CPython315CallFixedPurposeOneArgConstruction.json",
                    "CallFixedPurposeOneArgConstructionExtracted.v",
                ),
            )
            for (
                capability,
                builder,
                generator,
                report_name,
                rocq_name,
            ) in call_core_provider_specs:
                if capability not in selected_call_capabilities:
                    continue
                try:
                    capability_report = builder(args.cpython_root)
                    capability_certificate = generator(capability_report)
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    ValueError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=call_provider_id(capability),
                        consumer_family="CALL",
                        consumer_capability=capability,
                        error=error,
                    )
                else:
                    call_core_reports[capability] = capability_report
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=call_provider_id(capability),
                        consumer_families=("CALL",),
                        consumer_capabilities=(capability,),
                    )
                    auxiliary_outputs.append(
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated"
                            / report_name,
                            _render_json(capability_report.to_dict()),
                        )
                    )
                    auxiliary_outputs.append(
                        (
                            args.rocq_root
                            / "sequential/cpython_call/generated"
                            / rocq_name,
                            capability_certificate,
                        )
                    )

            if set(call_core_reports) == set(CALL_CORE_CAPABILITIES):
                call_report = combine_call_capability_reports(
                    call_core_reports[CALL_PYTHON_FRAME_CAPABILITY],
                    call_core_reports[CALL_NON_PYTHON_GENERAL_CAPABILITY],
                    call_core_reports[CALL_BUILTIN_FAST_CAPABILITY],
                    call_core_reports[CALL_METHOD_DESCRIPTOR_CAPABILITY],
                    call_core_reports[CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY],
                    call_core_reports[CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY],
                )
                call_certificate = generate_call_capability_compatibility_rocq()
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315CallConstruction.json",
                            _render_json(call_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_call/generated/CallPyExactArgsConstructionExtracted.v",
                            call_certificate,
                        ),
                    )
                )

            if CALL_PURPOSE_CAPABILITY in selected_call_capabilities:
                try:
                    call_purpose_report = build_call_purpose_construction_report(
                        args.cpython_root
                    )
                    call_purpose_certificate = (
                        generate_call_purpose_construction_rocq(
                            call_purpose_report
                        )
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    CallPurposeConstructionCodegenError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=call_provider_id(CALL_PURPOSE_CAPABILITY),
                        consumer_family="CALL",
                        consumer_capability=CALL_PURPOSE_CAPABILITY,
                        error=error,
                    )
                else:
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=call_provider_id(CALL_PURPOSE_CAPABILITY),
                        consumer_families=("CALL",),
                        consumer_capabilities=(CALL_PURPOSE_CAPABILITY,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated/CPython315CallPurposeConstruction.json",
                                _render_json(call_purpose_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_call/generated/CallPurposeConstructionExtracted.v",
                                call_purpose_certificate,
                            ),
                        )
                    )

            if CALL_ALLOC_INIT_CAPABILITY in selected_call_capabilities:
                try:
                    call_alloc_init_report = (
                        build_call_alloc_init_construction_report(
                            args.cpython_root
                        )
                    )
                    call_alloc_init_certificate = generate_call_alloc_init_rocq(
                        call_alloc_init_report
                    )
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    ValueError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=call_provider_id(CALL_ALLOC_INIT_CAPABILITY),
                        consumer_family="CALL",
                        consumer_capability=CALL_ALLOC_INIT_CAPABILITY,
                        error=error,
                    )
                else:
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=call_provider_id(CALL_ALLOC_INIT_CAPABILITY),
                        consumer_families=("CALL",),
                        consumer_capabilities=(CALL_ALLOC_INIT_CAPABILITY,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated/CPython315CallAllocInitConstruction.json",
                                _render_json(call_alloc_init_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_call/generated/CallAllocInitConstructionExtracted.v",
                                call_alloc_init_certificate,
                            ),
                        )
                    )
        if (
            installation_report is not None
            and "CALL_KW" in selected_families
        ):
            call_kw_provider_specs = (
                (
                    CALL_KW_PYTHON_FRAME_CAPABILITY,
                    build_python_frame_call_kw_construction_report,
                    generate_python_frame_call_kw_construction_rocq,
                    "CPython315CallKwPythonFrameConstruction.json",
                    "CallKwPythonFrameConstructionExtracted.v",
                ),
                (
                    CALL_KW_BOUND_METHOD_CAPABILITY,
                    build_bound_method_call_kw_construction_report,
                    generate_bound_method_call_kw_construction_rocq,
                    "CPython315CallKwBoundMethodConstruction.json",
                    "CallKwBoundMethodConstructionExtracted.v",
                ),
                (
                    CALL_KW_NON_PYTHON_CAPABILITY,
                    build_non_python_call_kw_construction_report,
                    generate_non_python_call_kw_construction_rocq,
                    "CPython315CallKwNonPythonConstruction.json",
                    "CallKwNonPythonConstructionExtracted.v",
                ),
            )
            for capability, builder, generator, report_name, rocq_name in (
                call_kw_provider_specs
            ):
                if capability not in selected_call_kw_capabilities:
                    continue
                try:
                    capability_report = builder(args.cpython_root)
                    capability_certificate = generator(capability_report)
                except (
                    CacheConstructionError,
                    ExtractionError,
                    OSError,
                    subprocess.SubprocessError,
                    CallKwCapabilityCodegenError,
                    ValueError,
                ) as error:
                    _record_capability_provider_failure(
                        capability_provider_failures,
                        provider_status_by_id,
                        provider_id=call_kw_provider_id(capability),
                        consumer_family="CALL_KW",
                        consumer_capability=capability,
                        error=error,
                    )
                else:
                    call_kw_reports[capability] = capability_report
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=call_kw_provider_id(capability),
                        consumer_families=("CALL_KW",),
                        consumer_capabilities=(capability,),
                    )
                    auxiliary_outputs.extend(
                        (
                            (
                                args.rocq_root
                                / "tools/cpython_specialize/generated"
                                / report_name,
                                _render_json(capability_report.to_dict()),
                            ),
                            (
                                args.rocq_root
                                / "sequential/cpython_call/generated"
                                / rocq_name,
                                capability_certificate,
                            ),
                        )
                    )

            if set(call_kw_reports) == set(CALL_KW_CAPABILITIES):
                call_kw_report = combine_call_kw_capability_reports(
                    call_kw_reports[CALL_KW_PYTHON_FRAME_CAPABILITY],
                    call_kw_reports[CALL_KW_BOUND_METHOD_CAPABILITY],
                    call_kw_reports[CALL_KW_NON_PYTHON_CAPABILITY],
                )
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315CallKwConstruction.json",
                            _render_json(call_kw_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_call/generated/CallKwConstructionExtracted.v",
                            generate_call_kw_capability_compatibility_rocq(
                                call_kw_reports[
                                    CALL_KW_BOUND_METHOD_CAPABILITY
                                ]
                            ),
                        ),
                    )
                )
        if (
            installation_report is not None
            and "CALL_FUNCTION_EX" in selected_families
        ):
            try:
                call_ex_report = build_call_ex_construction_report(
                    args.cpython_root
                )
                call_ex_certificate = generate_call_ex_construction_rocq(
                    call_ex_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                CallExConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="call-ex-construction",
                    consumer_families=("CALL_FUNCTION_EX",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315CallExConstruction.json",
                            _render_json(call_ex_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_call/generated/CallExConstructionExtracted.v",
                            call_ex_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "LOAD_GLOBAL" in selected_families
        ):
            try:
                load_global_report = build_load_global_construction_report(
                    args.cpython_root
                )
                load_global_certificate = generate_load_global_construction_rocq(
                    load_global_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                LoadGlobalConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="load-global-construction",
                    consumer_families=("LOAD_GLOBAL",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315LoadGlobalConstruction.json",
                            _render_json(load_global_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_load_global/generated/LoadGlobalConstructionExtracted.v",
                            load_global_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "COMPARE_OP" in selected_families
        ):
            try:
                comparison_report = build_installation_certificate_report(
                    args.cpython_root
                )
                comparison_certificate = generate_installation_certificate_rocq(
                    comparison_report
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="comparison-installation",
                    consumer_families=("COMPARE_OP",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315InstallationCertificates.json",
                            _render_json(comparison_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_compare_op/generated/CompareOpInstallationExtracted.v",
                            comparison_certificate,
                        ),
                    )
                )
        if (
            installation_report is not None
            and "LOAD_SUPER_ATTR" in selected_families
        ):
            try:
                load_super_attr_report = (
                    build_load_super_attr_construction_report(args.cpython_root)
                )
                load_super_attr_certificate = (
                    generate_load_super_attr_construction_rocq(
                        load_super_attr_report
                    )
                )
            except (
                CacheConstructionError,
                ExtractionError,
                OSError,
                subprocess.SubprocessError,
                LoadSuperAttrConstructionCodegenError,
            ) as error:
                _record_provider_failure(
                    provider_failures,
                    provider_status_by_id,
                    provider_id="load-super-attr-construction",
                    consumer_families=("LOAD_SUPER_ATTR",),
                    error=error,
                )
            else:
                auxiliary_outputs.extend(
                    (
                        (
                            args.rocq_root
                            / "tools/cpython_specialize/generated/CPython315LoadSuperAttrConstruction.json",
                            _render_json(load_super_attr_report.to_dict()),
                        ),
                        (
                            args.rocq_root
                            / "sequential/cpython_load_super_attr/generated/LoadSuperAttrConstructionExtracted.v",
                            load_super_attr_certificate,
                        ),
                    )
                )
        if installation_report is not None:
            for provider_id, consumer_families in sorted(
                EAGER_PROVIDER_CONSUMERS.items()
            ):
                if (
                    selected_families.intersection(consumer_families)
                    and provider_id not in provider_status_by_id
                ):
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=provider_id,
                        consumer_families=consumer_families,
                    )

        for opcode in opcodes:
            if installation_report is None:
                break
            instruction_family = session.analysis.instructions[opcode].family
            family = (
                instruction_family.name
                if instruction_family is not None
                else None
            )
            provider_failure = (
                provider_failures.get(family) if family is not None else None
            )
            if provider_failure is not None:
                _, diagnostic = provider_failure
                plans.append(_failed_extraction(opcode, diagnostic))
                continue
            try:
                rule = extract_from_session(session, opcode)
            except ExtractionError as error:
                plans.append(_failed_extraction(opcode, str(error)))
                continue
            capability = (
                load_attr_capability(rule)
                if rule.family == "LOAD_ATTR"
                else call_capability(rule)
                if rule.family == "CALL"
                else call_kw_capability(rule)
                if rule.family == "CALL_KW"
                else None
            )
            evidence_capability = (
                load_attr_evidence_capability(rule)
                if rule.family == "LOAD_ATTR"
                else capability
            )
            capability_failure = (
                capability_provider_failures.get(evidence_capability)
                if evidence_capability is not None
                else None
            )
            if capability_failure is not None:
                _, diagnostic = capability_failure
                plans.append(_failed_extraction(opcode, diagnostic))
                continue

            generic_evidence = None
            unpack_evidence = None
            truth_evidence = None
            compare_evidence = None
            direct_subscript_evidence = None
            construction_evidence = None
            compcert_evidence: CompCertClightEvidence | None = None
            compcert_bundle = None
            try:
                if rule.family == "BINARY_OP":
                    if "d -> action ( left_o , right_o )" in rule.fast_action.body:
                        if binary_extend_report is None:
                            try:
                                binary_extend_report = (
                                    build_binary_extend_construction_report(
                                        args.cpython_root
                                    )
                                )
                                binary_extend_certificate = (
                                    generate_binary_extend_construction_rocq(
                                        binary_extend_report
                                    )
                                )
                            except (
                                CacheConstructionError,
                                ExtractionError,
                                OSError,
                                subprocess.SubprocessError,
                                BinaryExtendConstructionCodegenError,
                            ) as error:
                                raise ValueError(str(error)) from error
                            auxiliary_outputs.extend(
                                (
                                    (
                                        args.rocq_root
                                        / "tools/cpython_specialize/generated/CPython315BinaryExtendConstruction.json",
                                        _render_json(
                                            binary_extend_report.to_dict()
                                        ),
                                    ),
                                    (
                                        args.rocq_root
                                        / "sequential/cpython_binary_extend/generated/BinaryOpExtendConstructionExtracted.v",
                                        binary_extend_certificate,
                                    ),
                                )
                            )
                        construction_evidence = (
                            binary_extend_construction_evidence(
                                rule, binary_extend_report
                            )
                        )
                    else:
                        generic_evidence = generic_operation_evidence(
                            rule, installation_report
                        )
                    if (
                        generic_evidence is not None
                        and any(
                            fragment in rule.fast_action.body
                            for fragment in (
                                "PyUnicode_Concat",
                                "PyUnicode_Append",
                            )
                        )
                    ):
                        if unicode_add_report is None:
                            try:
                                unicode_add_report = (
                                    build_unicode_add_construction_report(
                                        args.cpython_root
                                    )
                                )
                                unicode_add_certificate = (
                                    generate_unicode_add_construction_rocq(
                                        unicode_add_report
                                    )
                                )
                            except (
                                CacheConstructionError,
                                ExtractionError,
                                OSError,
                                subprocess.SubprocessError,
                                UnicodeAddConstructionCodegenError,
                            ) as error:
                                raise ValueError(str(error)) from error
                            auxiliary_outputs.extend(
                                (
                                    (
                                        args.rocq_root
                                        / "tools/cpython_specialize/generated/CPython315UnicodeAddConstruction.json",
                                        _render_json(unicode_add_report.to_dict()),
                                    ),
                                    (
                                        args.rocq_root
                                        / "sequential/cpython_unicode_add/generated/UnicodeAddConstructionExtracted.v",
                                        unicode_add_certificate,
                                    ),
                                )
                            )
                        construction_evidence = (
                            unicode_add_construction_evidence(
                                rule, unicode_add_report
                            )
                        )
                        # The Unicode construction certificate includes the
                        # NB_ADD selector leaf and therefore supersedes the
                        # older standalone selector evidence.
                        generic_evidence = None
                    if (
                        generic_evidence is not None
                        and generic_evidence.operation == "subscript"
                    ):
                        try:
                            direct_subscript_evidence = subscript_evidence(
                                rule, installation_report
                            )
                        except ValueError:
                            if rule.fast_action.kind != "macro":
                                raise
                            try:
                                construction_report = (
                                    build_subscript_getitem_construction_report(
                                        args.cpython_root, rule.name
                                    )
                                )
                                construction_rocq = (
                                    generate_subscript_getitem_construction_rocq(
                                        construction_report
                                    )
                                )
                                construction_evidence = (
                                    getitem_construction_evidence(
                                        rule, construction_report
                                    )
                                )
                                # The hybrid construction certificate already
                                # contains the selected NB_SUBSCR generic path.
                                # Keeping the older selector evidence as a
                                # second authority makes structural synthesis
                                # ambiguous.
                                generic_evidence = None
                            except (
                                CacheConstructionError,
                                ExtractionError,
                                OSError,
                                subprocess.SubprocessError,
                            ) as error:
                                raise ValueError(str(error)) from error
                            auxiliary_outputs.extend(
                                (
                                    (
                                        args.rocq_root
                                        / "tools/cpython_specialize/generated/CPython315SubscriptGetitemConstruction.json",
                                        _render_json(
                                            construction_report.to_dict()
                                        ),
                                    ),
                                    (
                                        args.rocq_root
                                        / "sequential/cpython_subscr/generated/SubscriptGetitemConstructionExtracted.v",
                                        construction_rocq,
                                    ),
                                )
                            )
                elif rule.family == "UNPACK_SEQUENCE":
                    if unpack_report is None:
                        raise ValueError("unpack installation report is missing")
                    unpack_evidence = unpack_sequence_evidence(
                        rule, unpack_report
                    )
                elif rule.family == "TO_BOOL":
                    if (
                        rule.fast_action.kind == "macro"
                        and "tp_version_tag" in rule.fast_action.body
                        and "PyStackRef_True" in rule.fast_action.body
                    ):
                        if to_bool_always_true_report is None:
                            try:
                                to_bool_always_true_report = (
                                    build_to_bool_always_true_construction_report(
                                        args.cpython_root
                                    )
                                )
                                to_bool_always_true_certificate = (
                                    generate_to_bool_always_true_construction_rocq(
                                        to_bool_always_true_report
                                    )
                                )
                            except (
                                CacheConstructionError,
                                ExtractionError,
                                OSError,
                                subprocess.SubprocessError,
                            ) as error:
                                raise ValueError(str(error)) from error
                            auxiliary_outputs.extend(
                                (
                                    (
                                        args.rocq_root
                                        / "tools/cpython_specialize/generated/CPython315ToBoolAlwaysTrueConstruction.json",
                                        _render_json(
                                            to_bool_always_true_report.to_dict()
                                        ),
                                    ),
                                    (
                                        args.rocq_root
                                        / "sequential/cpython_to_bool/generated/ToBoolAlwaysTrueConstructionExtracted.v",
                                        to_bool_always_true_certificate,
                                    ),
                                )
                            )
                        construction_evidence = always_true_construction_evidence(
                            rule, to_bool_always_true_report
                        )
                    else:
                        truth_evidence = truthiness_evidence(
                            rule, installation_report
                        )
                elif rule.family == "COMPARE_OP":
                    compare_evidence = comparison_evidence(
                        rule, installation_report
                    )
                elif rule.family == "LOAD_CONST":
                    construction_evidence = load_const_construction_evidence(
                        rule, session
                    )
                elif rule.family == "LOAD_GLOBAL":
                    if load_global_report is None:
                        raise ValueError(
                            "LOAD_GLOBAL construction report is missing"
                        )
                    construction_evidence = load_global_construction_evidence(
                        rule, load_global_report
                    )
                elif rule.family == "LOAD_SUPER_ATTR":
                    if load_super_attr_report is None:
                        raise ValueError(
                            "LOAD_SUPER_ATTR construction report is missing"
                        )
                    construction_evidence = load_super_attr_construction_evidence(
                        rule, load_super_attr_report
                    )
                elif rule.family == "LOAD_ATTR":
                    if type_invalidation_report is None:
                        raise ValueError(
                            "LOAD_ATTR type invalidation report is missing"
                        )
                    if capability == LOAD_ATTR_DIRECT_CAPABILITY:
                        direct_report = load_attr_reports.get(
                            evidence_capability or ""
                        )
                        if direct_report is None:
                            raise ValueError(
                                "direct LOAD_ATTR construction report is missing"
                            )
                        construction_evidence = load_attr_construction_evidence(
                            rule,
                            direct_report,
                            type_invalidation_report,
                        )
                    elif capability == LOAD_ATTR_CALLABLE_CAPABILITY:
                        callable_report = load_attr_callable_reports.get(
                            evidence_capability or ""
                        )
                        if (
                            callable_report is None
                            or version_invalidation_report is None
                        ):
                            raise ValueError(
                                "callable LOAD_ATTR construction/invalidation "
                                "report is missing"
                            )
                        construction_evidence = (
                            load_attr_callable_construction_evidence(
                                rule,
                                callable_report,
                                version_invalidation_report,
                            )
                        )
                    elif capability == LOAD_ATTR_METHOD_CAPABILITY:
                        if load_attr_method_report is None:
                            raise ValueError(
                                "method LOAD_ATTR construction report is missing"
                            )
                        construction_evidence = (
                            load_attr_method_construction_evidence(
                                rule,
                                load_attr_method_report,
                                type_invalidation_report,
                            )
                        )
                    elif capability == LOAD_ATTR_CLASS_CAPABILITY:
                        class_report = load_attr_class_reports.get(
                            evidence_capability or ""
                        )
                        if class_report is None:
                            raise ValueError(
                                "class LOAD_ATTR construction report is missing"
                            )
                        construction_evidence = (
                            load_attr_class_construction_evidence(
                                rule,
                                class_report,
                                type_invalidation_report,
                            )
                        )
                    else:
                        raise ValueError(
                            "LOAD_ATTR source structure has no evidence capability"
                        )
                elif rule.family == "STORE_ATTR":
                    if (
                        store_attr_report is None
                        or version_invalidation_report is None
                    ):
                        raise ValueError(
                            "STORE_ATTR construction/invalidation report is missing"
                        )
                    construction_evidence = store_attr_construction_evidence(
                        rule,
                        store_attr_report,
                        version_invalidation_report,
                    )
                elif rule.family == "CALL":
                    if capability in CALL_CORE_CAPABILITIES:
                        capability_report = call_core_reports.get(capability)
                        if capability_report is None:
                            raise ValueError(
                                f"{capability} construction report is missing"
                            )
                        evidence_binders = {
                            CALL_PYTHON_FRAME_CAPABILITY: (
                                call_frame_construction_evidence
                            ),
                            CALL_NON_PYTHON_GENERAL_CAPABILITY: (
                                call_non_python_construction_evidence
                            ),
                            CALL_BUILTIN_FAST_CAPABILITY: (
                                call_builtin_construction_evidence
                            ),
                            CALL_METHOD_DESCRIPTOR_CAPABILITY: (
                                call_method_descriptor_construction_evidence
                            ),
                            CALL_ONE_ARG_BUILTIN_CLASS_CAPABILITY: (
                                call_fixed_purpose_construction_evidence
                            ),
                            CALL_FIXED_PURPOSE_ONE_ARG_CAPABILITY: (
                                call_fixed_purpose_construction_evidence
                            ),
                        }
                        construction_evidence = evidence_binders[capability](
                            rule, capability_report
                        )
                    elif capability == CALL_PURPOSE_CAPABILITY:
                        if call_purpose_report is None:
                            raise ValueError(
                                "call-purpose construction report is missing"
                            )
                        construction_evidence = call_purpose_construction_evidence(
                            rule, call_purpose_report
                        )
                    elif capability == CALL_ALLOC_INIT_CAPABILITY:
                        if call_alloc_init_report is None:
                            raise ValueError(
                                "alloc-init construction report is missing"
                            )
                        construction_evidence = call_alloc_init_construction_evidence(
                            rule, call_alloc_init_report
                        )
                    else:
                        raise ValueError(
                            "CALL source structure has no evidence capability"
                        )
                elif rule.family == "CALL_KW":
                    try:
                        construction_evidence = call_extended_construction_evidence(
                            rule,
                            call_kw_report=call_kw_reports.get(capability),
                        )
                    except ValueError:
                        # Unknown extended-call shapes remain unsupported;
                        # never fall back to an opcode-name backend.
                        construction_evidence = None
                elif rule.family == "CALL_FUNCTION_EX":
                    try:
                        construction_evidence = call_extended_construction_evidence(
                            rule,
                            call_ex_report=call_ex_report,
                        )
                    except ValueError:
                        construction_evidence = None
                elif rule.family in {"JUMP_BACKWARD", "RESUME"}:
                    if control_flow_report is None:
                        raise ValueError(
                            "control-transfer construction report is missing"
                        )
                    construction_evidence = (
                        control_transfer_construction_evidence(
                            rule, control_flow_report
                        )
                    )
                elif rule.family == "SEND":
                    if send_report is None:
                        raise ValueError("SEND construction report is missing")
                    construction_evidence = send_construction_evidence(
                        rule, send_report
                    )
                elif rule.family == "GET_ITER":
                    if get_iter_report is None:
                        raise ValueError("GET_ITER construction report is missing")
                    construction_evidence = get_iter_construction_evidence(
                        rule, get_iter_report
                    )
                elif rule.family == "FOR_ITER":
                    if for_iter_report is None:
                        raise ValueError("FOR_ITER construction report is missing")
                    construction_evidence = for_iter_construction_evidence(
                        rule, for_iter_report
                    )
                elif rule.family == "STORE_SUBSCR":
                    if store_subscr_report is None:
                        raise ValueError(
                            "STORE_SUBSCR construction report is missing"
                        )
                    construction_evidence = store_subscr_construction_evidence(
                        rule, store_subscr_report
                    )
                elif rule.family == "CONTAINS_OP":
                    if contains_op_report is None:
                        raise ValueError(
                            "CONTAINS_OP construction report is missing"
                        )
                    construction_evidence = contains_op_construction_evidence(
                        rule, contains_op_report
                    )
                c_observation_capability = compcert_capability(
                    rule,
                    generic_evidence=generic_evidence,
                    truth_evidence=truth_evidence,
                    subscript_evidence=direct_subscript_evidence,
                    construction_evidence=construction_evidence,
                    comparison_evidence=compare_evidence,
                    unpack_evidence=unpack_evidence,
                )
                if (
                    args.require_compcert_for_helper_actions
                    and rule.fast_action.helper is not None
                    and c_observation_capability is None
                ):
                    compcert_requirement_failures.add(rule.name)
                    raise ValueError(
                        "helper-bearing action has no source-shaped CompCert "
                        f"capability: {rule.fast_action.helper}"
                    )
                if (
                    c_observation_capability is not None
                    and compcert_toolchain is not None
                ):
                    try:
                        compcert_bundle = (
                            build_guard_selected_compcert_evidence(
                                cpython_root=args.cpython_root,
                                project_root=args.rocq_root,
                                rule=rule,
                                installation_report=installation_report,
                                output_dir=compcert_output / rule.name,
                                toolchain=compcert_toolchain,
                                generic_evidence=generic_evidence,
                                truth_evidence=truth_evidence,
                                subscript_evidence=direct_subscript_evidence,
                                construction_evidence=construction_evidence,
                                comparison_evidence=compare_evidence,
                                unpack_evidence=unpack_evidence,
                                contains_op_report=contains_op_report,
                            )
                        )
                    except CompCertEvidenceFactoryError as error:
                        if (
                            args.require_compcert_for_supported
                            or (
                                args.require_compcert_for_helper_actions
                                and rule.fast_action.helper is not None
                            )
                        ):
                            compcert_requirement_failures.add(rule.name)
                        raise ValueError(str(error)) from error
                    compcert_evidence = compcert_bundle.evidence
                    compcert_evidence_by_rule[rule.name] = compcert_evidence
                    evidence_path = (
                        compcert_output / rule.name / "CompCertEvidence.json"
                    )
                    evidence_path.write_text(
                        json.dumps(
                            compcert_evidence.to_dict(),
                            indent=2,
                            sort_keys=True,
                        )
                        + "\n"
                    )
                    _record_provider_success(
                        provider_status_by_id,
                        provider_id=f"compcert-evidence:{rule.name}",
                        consumer_families=(rule.family,),
                        consumer_capabilities=(c_observation_capability,),
                    )
                elif (
                    c_observation_capability is not None
                    and (
                        args.require_compcert_for_supported
                        or (
                            args.require_compcert_for_helper_actions
                            and rule.fast_action.helper is not None
                        )
                    )
                ):
                    raise ValueError(
                        "supported source shape lacks required CompCert evidence"
                    )
            except ValueError as error:
                provisional = build_proof_plan(
                    rule,
                    generic_evidence=generic_evidence,
                    unpack_evidence=unpack_evidence,
                    truth_evidence=truth_evidence,
                    comparison_evidence=compare_evidence,
                    subscript_evidence=direct_subscript_evidence,
                    construction_evidence=construction_evidence,
                    source_root=args.cpython_root,
                    c_helper_verification=compact_long_c_verification,
                    installation_report=installation_report,
                    **_compcert_proof_kwargs(compcert_evidence),
                )
                if frozen_policy is not None:
                    provisional = reject_provisional_plan(
                        provisional,
                        provisional_policy_errors(provisional, frozen_policy),
                    )
                plans.append(
                    replace(
                        provisional,
                        diagnostics=provisional.diagnostics + (str(error),),
                    )
                )
                continue
            provisional = build_proof_plan(
                rule,
                generic_evidence=generic_evidence,
                unpack_evidence=unpack_evidence,
                truth_evidence=truth_evidence,
                comparison_evidence=compare_evidence,
                subscript_evidence=direct_subscript_evidence,
                construction_evidence=construction_evidence,
                source_root=args.cpython_root,
                c_helper_verification=compact_long_c_verification,
                installation_report=installation_report,
                **_compcert_proof_kwargs(compcert_evidence),
            )
            if frozen_policy is not None:
                provisional = reject_provisional_plan(
                    provisional,
                    provisional_policy_errors(provisional, frozen_policy),
                )
            artifact = artifact_for_plan(provisional)
            if (
                provisional.match_status is not MatchStatus.UNIQUE
                or provisional.trust_status is TrustStatus.CONTRACT_REQUIRED
                or artifact is None
            ):
                if (
                    provisional.match_status is MatchStatus.UNIQUE
                    and provisional.trust_status is not TrustStatus.CONTRACT_REQUIRED
                    and artifact is None
                ):
                    provisional = replace(
                        provisional,
                        diagnostics=(
                            "matched template has no kernel artifact routing",
                        ),
                        shadow_status="not-run",
                    )
                plans.append(provisional)
                continue
            try:
                rocq = instantiate_rocq(
                    rule,
                    generic_evidence=generic_evidence,
                    installation_report=installation_report,
                    unpack_evidence=unpack_evidence,
                    truth_evidence=truth_evidence,
                    comparison_evidence=compare_evidence,
                    subscript_evidence=direct_subscript_evidence,
                    construction_evidence=construction_evidence,
                    fact_provenance_sha256=(
                        provisional.fact_provenance_sha256
                    ),
                    c_helper_verification=compact_long_c_verification,
                    generic_path_ir=provisional.generic_path_ir,
                    **_compcert_proof_kwargs(compcert_evidence),
                )
            except (CodegenError, ValueError) as error:
                if compcert_evidence is not None and (
                    args.require_compcert_for_supported
                    or (
                        args.require_compcert_for_helper_actions
                        and rule.fast_action.helper is not None
                    )
                ):
                    compcert_requirement_failures.add(rule.name)
                plans.append(
                    replace(
                        provisional,
                        diagnostics=provisional.diagnostics + (str(error),),
                        shadow_status="not-run",
                    )
                )
                continue
            if compcert_evidence is not None:
                assert compcert_toolchain is not None
                try:
                    compiled = compile_compcert_specialization_artifact(
                        project_root=args.rocq_root,
                        output_dir=compcert_output / rule.name,
                        rule=rule,
                        generated_source=rocq,
                        toolchain=compcert_toolchain,
                        rule_evidence=compcert_bundle,
                    )
                    rocq_relative = compiled.source_path.relative_to(
                        args.rocq_root.resolve()
                    ).as_posix()
                    kernel_relative = compiled.kernel_path.relative_to(
                        args.rocq_root.resolve()
                    ).as_posix()
                    specialization_source_relative = (
                        compiled.specialization_source_path.relative_to(
                            args.rocq_root.resolve()
                        ).as_posix()
                    )
                    specialization_kernel_relative = (
                        compiled.specialization_kernel_path.relative_to(
                            args.rocq_root.resolve()
                        ).as_posix()
                    )
                    plan = build_proof_plan(
                        rule,
                        generic_evidence=generic_evidence,
                        unpack_evidence=unpack_evidence,
                        truth_evidence=truth_evidence,
                        comparison_evidence=compare_evidence,
                        subscript_evidence=direct_subscript_evidence,
                        construction_evidence=construction_evidence,
                        generated_rocq=rocq_relative,
                        kernel_artifact=kernel_relative,
                        generated_rocq_sha256=compiled.source_sha256,
                        source_root=args.cpython_root,
                        c_helper_verification=compact_long_c_verification,
                        installation_report=installation_report,
                        **_compcert_proof_kwargs(compcert_evidence),
                    )
                    plan = replace(
                        plan,
                        artifact_identity=artifact_identity_for_plan(plan),
                    )
                    plan = mark_positive_binding_validated(plan, rocq)
                    plan = mark_compcert_kernel_binding_validated(
                        plan,
                        args.rocq_root,
                        specialization_source=(
                            specialization_source_relative
                        ),
                        specialization_kernel=(
                            specialization_kernel_relative
                        ),
                    )
                    plan = mark_kernel_proved(
                        plan,
                        kernel_artifact_sha256=compiled.kernel_sha256,
                        kernel_checker=(
                            f"CompCert {compcert_toolchain.version} / "
                            f"{compcert_toolchain.coqc}"
                        ),
                    )
                except (
                    CompCertEvidenceFactoryError,
                    KernelBindingError,
                    PositiveProofValidationError,
                    ValueError,
                ) as error:
                    if (
                        args.require_compcert_for_supported
                        or (
                            args.require_compcert_for_helper_actions
                            and rule.fast_action.helper is not None
                        )
                    ):
                        compcert_requirement_failures.add(rule.name)
                    plans.append(
                        replace(
                            provisional,
                            diagnostics=provisional.diagnostics
                            + (f"CompCert top-level proof failed: {error}",),
                            shadow_status="not-run",
                        )
                    )
                    continue
                plans.append(replace(plan, shadow_status="not-run"))
                continue
            try:
                routed = route_rule_artifact(
                    plan=provisional,
                    canonical=artifact,
                    generated_source=rocq,
                    project_root=args.rocq_root,
                    artifact_owners=artifact_owners,
                    owner=rule.name,
                    auxiliary_sources={
                        path.relative_to(args.rocq_root).as_posix(): source
                        for path, source in auxiliary_outputs
                        if path.suffix == ".v"
                    },
                )
            except (OSError, UnicodeError, ParameterizedArtifactError) as error:
                plans.append(
                    replace(
                        provisional,
                        diagnostics=provisional.diagnostics
                        + (
                            f"rule artifact routing failed: {error}",
                        ),
                        shadow_status="not-run",
                    )
                )
                continue
            artifact_identity = routed.identity
            artifact = routed.target
            rocq = routed.generated_source
            rocq_relative = artifact.generated_rocq
            parameterized_outputs = routed.outputs
            artifact_owners[rocq_relative] = rule.name
            kernel_relative = artifact.kernel_artifact
            plan = build_proof_plan(
                rule,
                generic_evidence=generic_evidence,
                unpack_evidence=unpack_evidence,
                truth_evidence=truth_evidence,
                comparison_evidence=compare_evidence,
                subscript_evidence=direct_subscript_evidence,
                construction_evidence=construction_evidence,
                generated_rocq=rocq_relative,
                kernel_artifact=kernel_relative,
                generated_rocq_sha256=sha256_text(rocq),
                source_root=args.cpython_root,
                c_helper_verification=compact_long_c_verification,
                installation_report=installation_report,
                **_compcert_proof_kwargs(compcert_evidence),
            )
            plan = replace(plan, artifact_identity=artifact_identity)
            if plan.claim_kind is ProofClaimKind.REFINEMENT:
                try:
                    plan = mark_positive_binding_validated(plan, rocq)
                except PositiveProofValidationError as error:
                    plans.append(
                        replace(
                            plan,
                            artifact_identity=None,
                            generated_rocq=None,
                            generated_rocq_sha256=None,
                            kernel_artifact=None,
                            diagnostics=plan.diagnostics
                            + (
                                "positive proof binding validation failed: "
                                f"{error}",
                            ),
                            positive_binding_validation_status="not-run",
                            shadow_status="not-run",
                        )
                    )
                    continue
            elif plan.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
                try:
                    plan = mark_failure_binding_validated(plan, rocq)
                except FailureWitnessValidationError as error:
                    plans.append(
                        replace(
                            plan,
                            artifact_identity=None,
                            generated_rocq=None,
                            generated_rocq_sha256=None,
                            kernel_artifact=None,
                            diagnostics=plan.diagnostics
                            + (
                                "failure-witness binding validation failed: "
                                f"{error}",
                            ),
                            failure_binding_validation_status="not-run",
                            shadow_status="not-run",
                        )
                    )
                    continue
            # The production prover must not consult the legacy
            # opcode-name backend.  Byte-for-byte shadow parity remains a
            # test-only migration oracle in test_templates.py.
            plan = replace(plan, shadow_status="not-run")
            plans.append(plan)
            rocq_outputs.extend(
                (args.rocq_root / path, source)
                for path, source in parameterized_outputs
            )

        if args.all_supported:
            # Selection is an output of structural matching, not an opcode
            # registry.  Extraction failures remain visible and make the
            # strict command fail instead of being silently filtered out.
            plans = [
                plan
                for plan in plans
                if plan.extraction_status is not ExtractionStatus.OK
                or plan.match_status is MatchStatus.UNIQUE
            ]
            selected_opcodes = tuple(plan.opcode for plan in plans)
        else:
            selected_opcodes = opcodes
        discovery = inventory_for(
            session,
            selection_mode=selection_mode,
            selected=selected_opcodes,
            reported=tuple(plan.opcode for plan in plans),
        )

    if args.preserve_canonical_auxiliaries and not _revision_isolated_outputs(
        auxiliary_outputs, rocq_outputs
    ):
        return 2
    outputs = (
        rocq_outputs
        if args.preserve_canonical_auxiliaries
        else auxiliary_outputs + rocq_outputs
    )
    outputs_ok = True
    for path, content in outputs:
        outputs_ok = _check_or_write(path, content, args.check) and outputs_ok
    if not outputs_ok:
        return 1

    incomplete = [
        plan
        for plan in plans
        if plan.extraction_status is not ExtractionStatus.OK
        or plan.match_status is not MatchStatus.UNIQUE
        or plan.proof_status is ProofStatus.NOT_RUN
        or plan.trust_status is TrustStatus.CONTRACT_REQUIRED
        or (
            plan.match_status is MatchStatus.UNIQUE
            and plan.generated_rocq is None
        )
        or plan.shadow_status == "semantic-review-required"
    ]
    kernel_candidates = [
        plan
        for plan in plans
        if plan.opcode not in compcert_evidence_by_rule
        and plan.extraction_status is ExtractionStatus.OK
        and plan.match_status is MatchStatus.UNIQUE
        and plan.trust_status is not TrustStatus.CONTRACT_REQUIRED
        and plan.generated_rocq is not None
        and plan.kernel_artifact is not None
        and plan.shadow_status != "semantic-review-required"
        and (
            plan.claim_kind is not ProofClaimKind.REFINEMENT
            or plan.positive_binding_validation_status == "passed"
        )
        and (
            plan.claim_kind is not ProofClaimKind.REFINEMENT_REFUTATION
            or plan.failure_binding_validation_status == "passed"
        )
    ]
    if args.kernel_check and kernel_candidates:
        targets = sorted(
            {
                plan.kernel_artifact
                for plan in kernel_candidates
                if plan.kernel_artifact is not None
            }
        )
        try:
            environment = os.environ.copy()
            local_opam_bin = args.rocq_root.resolve() / "_opam" / "bin"
            if (local_opam_bin / "rocq").is_file():
                environment["PATH"] = (
                    str(local_opam_bin)
                    + os.pathsep
                    + environment.get("PATH", "")
                )
            subprocess.run(
                ["make", *targets],
                cwd=args.rocq_root,
                env=environment,
                check=True,
            )
        except (OSError, subprocess.SubprocessError) as error:
            _emit_run_failure(
                args,
                stage="rocq-kernel-check",
                error=error,
                selection_mode=selection_mode,
                session=session,
                diagnostic_source="templates.cli:kernel-check",
            )
            return 2
        kernel_hashes = {
            target: sha256_file(args.rocq_root / target) for target in targets
        }
        if not (args.rocq_root / DEPENDENCY_FILE).is_file():
            _emit_run_failure(
                args,
                stage="rocq-kernel-binding",
                error=RuntimeError(
                    f"Rocq dependency graph is missing: {DEPENDENCY_FILE}"
                ),
                selection_mode=selection_mode,
                session=session,
                diagnostic_source="templates.kernel_binding",
            )
            return 2
        checker = rocq_version(Path(__file__).resolve().parents[3])
        candidate_opcodes = {plan.opcode for plan in kernel_candidates}
        checked_plans: list[ProofPlan] = []
        for plan in plans:
            if plan.opcode not in candidate_opcodes:
                checked_plans.append(plan)
                continue
            try:
                plan = mark_kernel_binding_validated(plan, args.rocq_root)
            except KernelBindingError as error:
                checked_plans.append(
                    replace(
                        plan,
                        diagnostics=plan.diagnostics
                        + (f"kernel dependency binding failed: {error}",),
                    )
                )
                continue
            kernel_hash = kernel_hashes[plan.kernel_artifact]
            if plan.claim_kind is ProofClaimKind.REFINEMENT:
                checked_plans.append(
                    mark_kernel_proved(
                        plan,
                        kernel_artifact_sha256=kernel_hash,
                        kernel_checker=checker,
                    )
                )
            elif plan.claim_kind is ProofClaimKind.REFINEMENT_REFUTATION:
                checked_plans.append(
                    mark_kernel_failure_region(
                        plan,
                        kernel_artifact_sha256=kernel_hash,
                        kernel_checker=checker,
                        negative_witness=plan.kernel_artifact,
                        negative_witness_sha256=kernel_hash,
                        negative_witness_theorem=(
                            plan.failure_adapter_theorem or ""
                        ),
                    )
                )
            else:
                raise ValueError(
                    f"kernel candidate lacks a proof claim: {plan.opcode}"
                )
        plans = checked_plans

    project_root = Path(__file__).resolve().parents[3]
    run_manifest = build_run_manifest(
        cpython_root=args.cpython_root,
        project_root=project_root,
        source_version=discovery.source_version,
        source_commit=discovery.source_commit,
        selection_mode=selection_mode,
        kernel_check_requested=(
            args.kernel_check or bool(compcert_evidence_by_rule)
        ),
        plans=plans,
        compcert_supported_required=args.require_compcert_for_supported,
        compcert_helper_actions_required=(
            args.require_compcert_for_helper_actions
        ),
    )
    tcb_inventory = build_tcb_inventory(
        manifest=run_manifest,
        plans=plans,
        project_root=project_root,
        c_helper_verification=compact_long_c_verification,
        compcert_evidence=tuple(compcert_evidence_by_rule.values()),
    )
    tcb_errors = validate_tcb_inventory(tcb_inventory, run_manifest)
    if tcb_errors:
        _emit_run_failure(
            args,
            stage="tcb-validation",
            error=RuntimeError("; ".join(tcb_errors)),
            selection_mode=selection_mode,
            session=session,
            diagnostic_source="templates.tcb.validate_tcb_inventory",
        )
        return 2
    try:
        soundness_report = template_soundness_report(project_root)
        validate_template_soundness_report(soundness_report, project_root)
    except TemplateSoundnessError as error:
        _emit_run_failure(
            args,
            stage="template-soundness-validation",
            error=error,
            selection_mode=selection_mode,
            session=session,
            diagnostic_source=(
                "templates.template_soundness."
                "validate_template_soundness_report"
            ),
        )
        return 2
    provider_statuses = tuple(
        provider_status_by_id[provider_id]
        for provider_id in sorted(provider_status_by_id)
    )
    plans_payload = {
        "schema_version": REPORT_SCHEMA_VERSION,
        "run_manifest": run_manifest.to_dict(),
        "tcb_inventory": tcb_inventory.to_dict(),
        "template_soundness": soundness_report,
        "evidence_providers": [
            status.to_dict() for status in provider_statuses
        ],
        "c_helper_verification": (
            None
            if compact_long_c_verification is None
            else compact_long_c_verification.to_dict()
        ),
        "discovery": discovery.to_dict(),
        "plans": [plan.to_dict() for plan in plans],
    }
    report = _summary(
        plans,
        discovery,
        run_manifest,
        tcb_inventory,
        soundness_report,
        provider_statuses,
        compact_long_c_verification,
    )
    try:
        validate_run(
            plans,
            discovery,
            run_manifest,
            artifact_root=args.rocq_root,
        )
        validate_summary(
            report,
            plans,
            discovery,
            run_manifest,
            tcb_inventory,
            soundness_report,
            provider_statuses,
            compact_long_c_verification,
            project_root=project_root,
        )
    except ReportValidationError as error:
        _emit_run_failure(
            args,
            stage="report-validation",
            error=error,
            selection_mode=selection_mode,
            session=session,
            diagnostic_source="templates.validation.validate_run",
        )
        return 2
    reports_ok = (
        _check_or_write(
            args.proof_plan_out, _render_json(plans_payload), args.check
        )
        and _check_or_write(args.report_out, _render_json(report), args.check)
    )
    if args.run_manifest_out is not None:
        reports_ok = (
            _check_or_write(
                args.run_manifest_out,
                _render_json(run_manifest.to_dict()),
                args.check,
            )
            and reports_ok
        )
    if args.tcb_inventory_out is not None:
        reports_ok = (
            _check_or_write(
                args.tcb_inventory_out,
                _render_json(tcb_inventory.to_dict()),
                args.check,
            )
            and reports_ok
        )
    if not discovery.selection_complete:
        print("source discovery/report accounting is incomplete", file=sys.stderr)
        return 2
    if compcert_requirement_failures:
        for plan in plans:
            if plan.opcode not in compcert_requirement_failures:
                continue
            print(
                f"{plan.opcode}: required CompCert evidence failed: "
                + "; ".join(plan.diagnostics),
                file=sys.stderr,
            )
        return 2
    if incomplete and not args.all_discovered:
        for plan in incomplete:
            print(
                f"{plan.opcode}: {plan.extraction_status}/"
                f"{plan.match_status}/{plan.proof_status}/{plan.trust_status}: "
                + "; ".join(plan.diagnostics),
                file=sys.stderr,
            )
        return 2
    return 0 if reports_ok else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    with project_run_lock(args.rocq_root):
        return _main_unlocked(argv)


if __name__ == "__main__":
    raise SystemExit(main())
