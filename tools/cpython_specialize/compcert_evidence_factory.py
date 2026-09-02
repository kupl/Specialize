"""Structure-directed construction of guard-selected CompCert evidence.

The standalone CompCert command and the ordinary inventory pipeline must not
maintain two opcode-name dispatch tables.  This module selects a C-observation
builder from already extracted semantic evidence: arithmetic selector,
Unicode construction, unary truth selector, or validated always-true
construction.  Generic behavior outside the selected guard is never parsed.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Mapping

from .compcert_bridge import (
    CompCertClightEvidence,
    CompCertToolchain,
    build_compact_binary_clight_evidence,
    build_consuming_float_binary_clight_evidence,
    build_float_binary_clight_evidence,
    build_guard_selected_iterator_clight_evidence,
    build_guard_selected_frame_transfer_clight_evidence,
    build_guard_selected_non_python_call_clight_evidence,
    build_guard_selected_call_periodic_clight_evidence,
    build_guard_selected_call_version_cache_clight_evidence,
    build_guarded_unary_clight_evidence,
    build_shared_leaf_clight_evidence,
    build_unicode_add_clight_evidence,
    build_unicode_inplace_add_clight_evidence,
    guard_selected_non_python_call_profile,
    _ALLOWED_COMPCERT_AXIOMS,
    _run,
)
from .binary_extend_compcert import (
    BinaryExtendRelationalClightEvidence,
    build_binary_extend_relational_clight_evidence,
)
from .binary_extend_construction import (
    build_binary_extend_construction_report,
)
from .binary_extend_construction_rocq_codegen import (
    BinaryExtendConstructionCodegenError,
    generate_binary_extend_construction_rocq,
)
from .binary_extend_relational_ir import (
    build_binary_extend_relational_ir,
)
from .call_len_compcert import (
    build_guard_selected_len_call_clight_evidence,
)
from .call_one_arg_compcert import (
    build_guard_selected_one_arg_call_clight_evidence,
)
from .subscript_compcert import (
    build_guard_selected_opaque_binary_call_clight_evidence,
    supports_guard_selected_opaque_binary_call,
)
from .indexed_sequence_compcert import (
    build_guard_selected_indexed_sequence_clight_evidence,
    supports_guard_selected_indexed_sequence,
)
from .contains_compcert import (
    build_guard_selected_opaque_membership_call_clight_evidence,
    supports_guard_selected_opaque_membership_call,
)
from .comparison_compcert import (
    build_guard_selected_normalized_binary_clight_evidence,
    supports_guard_selected_normalized_binary,
)
from .unpack_compcert import (
    build_guard_selected_sequence_unpack_clight_evidence,
    supports_guard_selected_sequence_unpack,
)
from .store_subscr_compcert import (
    build_guard_selected_store_subscr_clight_evidence,
    supports_guard_selected_store_subscr,
)
from .load_attr_compcert import (
    build_guard_selected_load_attr_clight_evidence,
    supports_guard_selected_load_attr,
)
from .store_attr_compcert import (
    build_guard_selected_store_attr_clight_evidence,
    supports_guard_selected_store_attr,
)
from .load_global_compcert import (
    build_guard_selected_load_global_clight_evidence,
    supports_guard_selected_load_global,
)
from .control_transfer_compcert import (
    build_guard_selected_control_transfer_clight_evidence,
    supports_guard_selected_control_transfer,
)
from .contains_op_component_construction import ContainsOpConstructionReport
from .compcert_receipt_validation import (
    CompCertReceiptDependencyAudit,
    CompCertReceiptDependencyError,
    validate_compcert_receipt_dependencies,
    write_compcert_receipt_dependency_sidecar,
)
from .generic_path_ir import (
    GenericPathIR,
    extract_always_true_guard_directed_generic_path,
    extract_construction_guard_directed_generic_path,
    extract_contains_guard_directed_generic_path,
    extract_comparison_guard_directed_generic_path,
    extract_guard_directed_generic_path,
    extract_load_global_guard_directed_generic_path,
    extract_load_attr_guard_directed_generic_path,
    extract_store_attr_guard_directed_generic_path,
    extract_subscript_guard_directed_generic_path,
    extract_store_subscr_guard_directed_generic_path,
    extract_truthiness_guard_directed_generic_path,
    extract_unpack_guard_directed_generic_path,
)
from .installations import InstallationReport
from .ir import SpecializationRule
from .templates.evidence import (
    ComparisonEvidence,
    ConstructionEvidence,
    GenericOperationEvidence,
    SubscriptEvidence,
    TruthinessEvidence,
    UnpackSequenceEvidence,
    generic_operation_evidence,
)


ARITHMETIC_OPERATIONS = frozenset({"add", "subtract", "multiply"})


class CompCertEvidenceFactoryError(ValueError):
    pass


@dataclass(frozen=True)
class CompCertProjectModuleSource:
    """A source-derived CRIS module that belongs to one evidence bundle."""

    logical_prefix: str
    module: str
    source: str
    source_sha256: str


@dataclass(frozen=True)
class CompCertRuleEvidence:
    """One rule's checked C evidence and the exact generic slice it used."""

    capability: str
    generic_path: GenericPathIR
    evidence: CompCertClightEvidence | BinaryExtendRelationalClightEvidence
    project_module_sources: tuple[CompCertProjectModuleSource, ...] = ()


@dataclass(frozen=True)
class CompCertSpecializationArtifact:
    """An isolated, kernel-checked specialization theorem and dependencies."""

    source_path: Path
    kernel_path: Path
    specialization_source_path: Path
    specialization_kernel_path: Path
    source_sha256: str
    kernel_sha256: str
    specialization_source_sha256: str
    specialization_kernel_sha256: str
    rocq_axioms: tuple[str, ...]
    receipt_dependency_path: Path | None = None
    receipt_dependency_sha256: str | None = None
    receipt_dependency_root: str | None = None
    receipt_paths: tuple[tuple[str, str, tuple[str, ...]], ...] = ()


_ALLOWED_CRIS_CONTEXTUAL_AXIOMS = frozenset(
    {
        "Eqdep.Eq_rect_eq.eq_rect_eq",
        "bisim_is_eq",
        "classic",
        "constructive_definite_description",
        "functional_extensionality_dep",
        "proof_irrelevance",
    }
)

# Final artifacts contain both the source/Clight theorem and the CRIS
# contextual-refinement wrapper.  Keep their reviewed axiom frontier in one
# exported set so callers do not accidentally audit only the CompCert half.
ALLOWED_FINAL_SPECIALIZATION_AXIOMS = frozenset(
    _ALLOWED_COMPCERT_AXIOMS | _ALLOWED_CRIS_CONTEXTUAL_AXIOMS
)


def compcert_capability(
    rule: SpecializationRule,
    *,
    generic_evidence: GenericOperationEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
) -> str | None:
    """Return a source-shape capability, never an opcode-name selection."""

    if rule.family == "TO_BOOL" and truth_evidence is not None:
        return "guarded-unary-observation"
    if supports_guard_selected_normalized_binary(
        rule, comparison_evidence
    ):
        return "guard-selected-normalized-binary-observation"
    if supports_guard_selected_sequence_unpack(rule, unpack_evidence):
        return "guard-selected-sequence-unpack-observation"
    if supports_guard_selected_indexed_sequence(rule, subscript_evidence):
        return "guard-selected-indexed-sequence-observation"
    if supports_guard_selected_opaque_binary_call(rule, subscript_evidence):
        return "guard-selected-opaque-binary-call-observation"
    if construction_evidence is not None:
        if supports_guard_selected_control_transfer(
            rule, construction_evidence
        ):
            return "guard-selected-control-transfer-observation"
        if supports_guard_selected_load_global(rule, construction_evidence):
            return "guard-selected-load-global-observation"
        if supports_guard_selected_load_attr(rule, construction_evidence):
            return "guard-selected-load-attr-observation"
        if supports_guard_selected_store_attr(rule, construction_evidence):
            return "guard-selected-store-attr-observation"
        if supports_guard_selected_store_subscr(
            rule, construction_evidence
        ):
            return "guard-selected-store-subscr-observation"
        if supports_guard_selected_opaque_membership_call(
            rule, construction_evidence
        ):
            return "guard-selected-opaque-binary-call-observation"
        if (
            construction_evidence.evidence_kind
            == "exact-builtin-class-one-arg"
            and construction_evidence.one_arg_call_observable_ir is not None
        ):
            return "guard-selected-one-arg-call-observation"
        if (
            construction_evidence.evidence_kind
            in {
                "exact-cfunction-direct-call",
                "exact-method-descriptor-direct-call",
            }
        ):
            return "guard-selected-call-payload-periodic-observation"
        if (
            construction_evidence.evidence_kind
            == "fixed-purpose-native-call"
            and construction_evidence.variant_id == "fixed-builtin-o"
            and construction_evidence.builtin_call_observable_ir is not None
        ):
            return "guard-selected-call-payload-periodic-observation"
        if (
            construction_evidence.evidence_kind
            == "fixed-purpose-native-call"
            and construction_evidence.variant_id == "fixed-len-one"
            and construction_evidence.len_call_observable_ir is not None
        ):
            return "guard-selected-len-call-observation"
        if construction_evidence.evidence_kind == "binary-extend-construction":
            return "guard-selected-binary-extend-relational-observation"
        if guard_selected_non_python_call_profile(
            rule, construction_evidence
        ) is not None:
            return "guard-selected-non-python-call-observation"
        if (
            construction_evidence.evidence_kind
            == "python-function-version-frame-entry"
        ):
            if construction_evidence.variant_id in {
                    "direct-exact",
                    "bound-exact",
                    "direct-exact-implicit-stack",
                    "bound-exact-implicit-stack",
            }:
                return "guard-selected-call-exact-frame-observation"
            if construction_evidence.variant_id in {
                "direct-general",
                "bound-general",
                "direct-general-implicit-stack",
                "bound-general-implicit-stack",
            }:
                return "guard-selected-call-general-frame-observation"
            return "guard-selected-call-version-cache-observation"
        if (
            construction_evidence.evidence_kind
            == "ordered-send-construction"
            and construction_evidence.variant_id == "generator-frame-entry"
        ):
            return "guard-selected-frame-transfer-observation"
        if (
            construction_evidence.evidence_kind
            == "ordered-get-iter-construction"
            and construction_evidence.variant_id in {
                "self-iterator-null-marker",
                "virtual-iteritem-tagged-zero",
            }
        ):
            return "guard-selected-iterator-observation"
        if (
            construction_evidence.evidence_kind
            == "ordered-for-iter-construction"
            and construction_evidence.variant_id
            in {
                "tagged-list-direct-step",
                "tagged-tuple-direct-step",
                "null-range-direct-step",
                "null-generator-frame-step",
                "tagged-virtual-iteritem-step",
            }
        ):
            return "guard-selected-iterator-observation"
        if (
            construction_evidence.evidence_kind
            == "to-bool-always-true-construction"
        ):
            return "guarded-unary-observation"
        if construction_evidence.evidence_kind == "unicode-add-construction":
            if construction_evidence.variant_id.startswith(
                "exact-string-inplace-store-observation"
            ):
                return "unicode-inplace-observation"
            return "unicode-identical-action"
    if (
        rule.family == "BINARY_OP"
        and generic_evidence is not None
        and generic_evidence.operation in ARITHMETIC_OPERATIONS
    ):
        return "binary-arithmetic-observation"
    return None


def build_guard_selected_compcert_evidence(
    *,
    cpython_root: Path,
    project_root: Path,
    rule: SpecializationRule,
    installation_report: InstallationReport,
    output_dir: Path,
    toolchain: CompCertToolchain,
    generic_evidence: GenericOperationEvidence | None = None,
    truth_evidence: TruthinessEvidence | None = None,
    subscript_evidence: SubscriptEvidence | None = None,
    construction_evidence: ConstructionEvidence | None = None,
    comparison_evidence: ComparisonEvidence | None = None,
    unpack_evidence: UnpackSequenceEvidence | None = None,
    contains_op_report: ContainsOpConstructionReport | None = None,
    source_overrides: Mapping[str, Path] | None = None,
) -> CompCertRuleEvidence:
    """Build evidence for the generic route reachable under the rule guard."""

    capability = compcert_capability(
        rule,
        generic_evidence=generic_evidence,
        truth_evidence=truth_evidence,
        subscript_evidence=subscript_evidence,
        construction_evidence=construction_evidence,
        comparison_evidence=comparison_evidence,
        unpack_evidence=unpack_evidence,
    )
    if capability is None:
        raise CompCertEvidenceFactoryError(
            "rule has no supported source-shaped CompCert observation"
        )
    if source_overrides and capability not in {
        "guard-selected-iterator-observation",
        "guard-selected-binary-extend-relational-observation",
        "guard-selected-frame-transfer-observation",
    }:
        raise CompCertEvidenceFactoryError(
            "source overrides are not yet threaded through this CompCert "
            f"capability: {capability}"
        )

    project_module_sources: tuple[CompCertProjectModuleSource, ...] = ()
    try:
        if supports_guard_selected_control_transfer(
            rule, construction_evidence
        ):
            assert construction_evidence is not None
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = (
                build_guard_selected_control_transfer_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    construction_evidence=construction_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            )
        elif supports_guard_selected_load_global(
            rule, construction_evidence
        ):
            assert construction_evidence is not None
            generic_path = extract_load_global_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_load_global_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif supports_guard_selected_load_attr(rule, construction_evidence):
            assert construction_evidence is not None
            generic_path = extract_load_attr_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_load_attr_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif supports_guard_selected_store_attr(
            rule, construction_evidence
        ):
            assert construction_evidence is not None
            generic_path = extract_store_attr_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_store_attr_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif supports_guard_selected_sequence_unpack(rule, unpack_evidence):
            assert unpack_evidence is not None
            generic_path = extract_unpack_guard_directed_generic_path(
                rule,
                cpython_root,
                unpack_evidence,
                defer_action_agreement_to_c=True,
            )
            evidence = build_guard_selected_sequence_unpack_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                unpack_evidence=unpack_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif supports_guard_selected_normalized_binary(
            rule, comparison_evidence
        ):
            assert comparison_evidence is not None
            generic_path = extract_comparison_guard_directed_generic_path(
                rule,
                cpython_root,
                comparison_evidence,
                defer_action_agreement_to_c=True,
            )
            evidence = (
                build_guard_selected_normalized_binary_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    comparison_evidence=comparison_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            )
        elif supports_guard_selected_store_subscr(
            rule, construction_evidence
        ):
            assert construction_evidence is not None
            generic_path = extract_store_subscr_guard_directed_generic_path(
                rule,
                cpython_root,
                construction_evidence,
                defer_action_agreement_to_c=True,
            )
            evidence = build_guard_selected_store_subscr_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "binary-extend-construction"
        ):
            construction_report = build_binary_extend_construction_report(
                cpython_root
            )
            if (
                construction_evidence.semantic_digest
                != construction_report.descriptor_table_sha256
            ):
                raise CompCertEvidenceFactoryError(
                    "binary-extend construction evidence changed before "
                    "relational CompCert extraction"
                )
            relational_ir = build_binary_extend_relational_ir(
                cpython_root,
                construction_report=construction_report,
                source_overrides=source_overrides,
            )
            generic_path = extract_construction_guard_directed_generic_path(
                rule,
                cpython_root,
                construction_evidence,
                source_overrides=source_overrides,
            )
            evidence = build_binary_extend_relational_clight_evidence(
                project_root=project_root,
                relational_ir=relational_ir,
                output_dir=output_dir,
                toolchain=toolchain,
            )
            construction_source = generate_binary_extend_construction_rocq(
                construction_report
            )
            project_module_sources = (
                CompCertProjectModuleSource(
                    logical_prefix=(
                        "CRIS.cpython_binary_extend.generated"
                    ),
                    module="BinaryOpExtendConstructionExtracted",
                    source=construction_source,
                    source_sha256=sha256(
                        construction_source.encode()
                    ).hexdigest(),
                ),
            )
        elif supports_guard_selected_opaque_membership_call(
            rule, construction_evidence
        ):
            assert construction_evidence is not None
            generic_path = extract_contains_guard_directed_generic_path(
                rule,
                cpython_root,
                construction_evidence,
                defer_action_agreement_to_c=True,
            )
            evidence = (
                build_guard_selected_opaque_membership_call_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    construction_evidence=construction_evidence,
                    construction_report=contains_op_report,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "exact-builtin-class-one-arg"
            and construction_evidence.one_arg_call_observable_ir is not None
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_one_arg_call_clight_evidence(
                project_root=project_root,
                observable_ir=(
                    construction_evidence.one_arg_call_observable_ir
                ),
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
            from .call_one_arg_component_construction import (
                build_one_arg_builtin_class_call_construction_report,
            )
            from .call_capability_construction_rocq_codegen import (
                generate_one_arg_builtin_class_call_construction_rocq,
            )
            from .templates.evidence import (
                call_fixed_purpose_construction_evidence,
            )

            construction_report = (
                build_one_arg_builtin_class_call_construction_report(
                    cpython_root
                )
            )
            rebuilt = call_fixed_purpose_construction_evidence(
                rule, construction_report
            )
            if (
                rebuilt.source_rule_binding_sha256
                != construction_evidence.source_rule_binding_sha256
                or rebuilt.one_arg_call_observable_ir
                != construction_evidence.one_arg_call_observable_ir
            ):
                raise CompCertEvidenceFactoryError(
                    "one-argument CALL construction changed before Rocq staging"
                )
            construction_source = (
                generate_one_arg_builtin_class_call_construction_rocq(
                    construction_report
                )
            )
            project_module_sources = (
                CompCertProjectModuleSource(
                    logical_prefix="CRIS.cpython_call.generated",
                    module=(
                        "CallOneArgBuiltinClassConstructionExtracted"
                    ),
                    source=construction_source,
                    source_sha256=sha256(
                        construction_source.encode()
                    ).hexdigest(),
                ),
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "fixed-purpose-native-call"
            and construction_evidence.variant_id == "fixed-len-one"
            and construction_evidence.len_call_observable_ir is not None
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_len_call_clight_evidence(
                project_root=project_root,
                observable_ir=(
                    construction_evidence.len_call_observable_ir
                ),
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
            # Bind the generated construction interface to this CPython
            # checkout as part of the isolated CompCert bundle.  Otherwise a
            # held-out 3.14 proof could accidentally import the worktree's
            # current-version construction module.
            from .call_fixed_component_construction import (
                build_fixed_purpose_one_arg_call_construction_report,
            )
            from .call_capability_construction_rocq_codegen import (
                generate_fixed_purpose_one_arg_call_construction_rocq,
            )
            from .templates.evidence import (
                call_fixed_purpose_construction_evidence,
            )

            construction_report = (
                build_fixed_purpose_one_arg_call_construction_report(
                    cpython_root
                )
            )
            rebuilt = call_fixed_purpose_construction_evidence(
                rule, construction_report
            )
            if (
                rebuilt.source_rule_binding_sha256
                != construction_evidence.source_rule_binding_sha256
                or rebuilt.len_call_observable_ir
                != construction_evidence.len_call_observable_ir
            ):
                raise CompCertEvidenceFactoryError(
                    "CALL_LEN construction changed before Rocq staging"
                )
            construction_source = (
                generate_fixed_purpose_one_arg_call_construction_rocq(
                    construction_report
                )
            )
            project_module_sources = (
                CompCertProjectModuleSource(
                    logical_prefix="CRIS.cpython_call.generated",
                    module=(
                        "CallFixedPurposeOneArgConstructionExtracted"
                    ),
                    source=construction_source,
                    source_sha256=sha256(
                        construction_source.encode()
                    ).hexdigest(),
                ),
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            in {
                "exact-cfunction-direct-call",
                "exact-method-descriptor-direct-call",
                "fixed-purpose-native-call",
            }
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_call_periodic_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif (
            construction_evidence is not None
            and guard_selected_non_python_call_profile(
                rule, construction_evidence
            ) is not None
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guard_selected_non_python_call_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "python-function-version-frame-entry"
        ):
            from .call_frame_component_construction import (
                build_python_frame_call_construction_report,
            )

            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            construction_report = (
                build_python_frame_call_construction_report(cpython_root)
            )
            evidence = (
                build_guard_selected_call_version_cache_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    construction_report=construction_report,
                    construction_evidence=construction_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "ordered-send-construction"
            and construction_evidence.variant_id == "generator-frame-entry"
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule,
                cpython_root,
                construction_evidence,
                source_overrides=source_overrides,
            )
            evidence = build_guard_selected_frame_transfer_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
                source_overrides=source_overrides,
            )
        elif (
            construction_evidence is not None
            and (
                (
                    construction_evidence.evidence_kind
                    == "ordered-get-iter-construction"
                    and construction_evidence.variant_id in {
                        "self-iterator-null-marker",
                        "virtual-iteritem-tagged-zero",
                    }
                )
                or (
                    construction_evidence.evidence_kind
                    == "ordered-for-iter-construction"
                    and construction_evidence.variant_id
                    in {
                        "tagged-list-direct-step",
                        "tagged-tuple-direct-step",
                        "null-range-direct-step",
                        "null-generator-frame-step",
                        "tagged-virtual-iteritem-step",
                    }
                )
            )
        ):
            generic_path = extract_construction_guard_directed_generic_path(
                rule,
                cpython_root,
                construction_evidence,
                source_overrides=source_overrides,
            )
            evidence = build_guard_selected_iterator_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                construction_evidence=construction_evidence,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
                source_overrides=source_overrides,
            )
        elif subscript_evidence is not None:
            generic_path = extract_subscript_guard_directed_generic_path(
                rule,
                cpython_root,
                subscript_evidence,
                defer_action_agreement_to_c=True,
            )
            if supports_guard_selected_indexed_sequence(
                rule, subscript_evidence
            ):
                evidence = (
                    build_guard_selected_indexed_sequence_clight_evidence(
                        cpython_root=cpython_root,
                        project_root=project_root,
                        rule=rule,
                        subscript_evidence=subscript_evidence,
                        generic_path=generic_path,
                        output_dir=output_dir,
                        toolchain=toolchain,
                    )
                )
            else:
                evidence = build_guard_selected_opaque_binary_call_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    subscript_evidence=subscript_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
        elif truth_evidence is not None:
            generic_path = extract_truthiness_guard_directed_generic_path(
                rule,
                cpython_root,
                truth_evidence,
                defer_action_agreement_to_c=True,
            )
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "to-bool-always-true-construction"
        ):
            generic_path = extract_always_true_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            evidence = build_guarded_unary_clight_evidence(
                cpython_root=cpython_root,
                project_root=project_root,
                rule=rule,
                generic_path=generic_path,
                output_dir=output_dir,
                toolchain=toolchain,
            )
        elif (
            construction_evidence is not None
            and construction_evidence.evidence_kind
            == "unicode-add-construction"
        ):
            route_evidence = generic_evidence or generic_operation_evidence(
                rule, installation_report
            )
            generic_path = extract_construction_guard_directed_generic_path(
                rule, cpython_root, construction_evidence
            )
            if generic_path.semantic_operation == (
                "unicode-inplace-add-store-observation"
            ):
                evidence = build_unicode_inplace_add_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    generic_evidence=route_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            else:
                evidence = build_unicode_add_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    generic_evidence=route_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
        else:
            if generic_evidence is None:
                raise CompCertEvidenceFactoryError(
                    "binary CompCert observation lacks generic evidence"
                )
            generic_path = extract_guard_directed_generic_path(
                rule,
                cpython_root,
                generic_evidence.switch_cases,
            )
            if generic_path.value_domain == "exact-float":
                if (
                    rule.fast_action.helper
                    == "_PyFloat_FromDouble_ConsumeInputs"
                ):
                    evidence = build_consuming_float_binary_clight_evidence(
                        cpython_root=cpython_root,
                        project_root=project_root,
                        rule=rule,
                        generic_evidence=generic_evidence,
                        generic_path=generic_path,
                        output_dir=output_dir,
                        toolchain=toolchain,
                    )
                else:
                    evidence = build_float_binary_clight_evidence(
                        cpython_root=cpython_root,
                        project_root=project_root,
                        rule=rule,
                        generic_evidence=generic_evidence,
                        generic_path=generic_path,
                        output_dir=output_dir,
                        toolchain=toolchain,
                    )
            elif generic_path.value_domain == "exact-int":
                evidence = build_shared_leaf_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    generic_evidence=generic_evidence,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
            else:
                evidence = build_compact_binary_clight_evidence(
                    cpython_root=cpython_root,
                    project_root=project_root,
                    rule=rule,
                    generic_path=generic_path,
                    output_dir=output_dir,
                    toolchain=toolchain,
                )
    except (
        OSError,
        ValueError,
        BinaryExtendConstructionCodegenError,
    ) as error:
        if isinstance(error, CompCertEvidenceFactoryError):
            raise
        raise CompCertEvidenceFactoryError(
            f"{rule.name} CompCert evidence construction failed: {error}"
        ) from error

    return CompCertRuleEvidence(
        capability=capability,
        generic_path=generic_path,
        evidence=evidence,
        project_module_sources=project_module_sources,
    )


def compile_compcert_specialization_artifact(
    *,
    project_root: Path,
    output_dir: Path,
    rule: SpecializationRule,
    generated_source: str,
    toolchain: CompCertToolchain,
    rule_evidence: CompCertRuleEvidence | None = None,
) -> CompCertSpecializationArtifact:
    """Kernel-check a generated top theorem in the evidence's Rocq switch.

    The project may contain ``.vo`` files built by another OCaml/Rocq switch.
    We therefore copy the transitive ``From CRIS... Require Import`` closure
    selected by the generated theorem and compile that closure in the same
    isolated load path as the Clight certificate.  This keeps the final
    kernel receipt independent of whichever Rocq switch last built the
    working tree.
    """

    project_root = project_root.resolve()
    output_dir = output_dir.resolve()
    common_dir = output_dir / "common"
    generated_dir = output_dir / "generated"
    if not common_dir.is_dir() or not generated_dir.is_dir():
        raise CompCertEvidenceFactoryError(
            "CompCert evidence directories are missing before top compilation"
        )
    receipt_audit: CompCertReceiptDependencyAudit | None = None
    if rule_evidence is not None:
        try:
            receipt_audit = validate_compcert_receipt_dependencies(
                capability=rule_evidence.capability,
                evidence_payload=rule_evidence.evidence.to_dict(),
                generated_source=generated_source,
            )
        except CompCertReceiptDependencyError as error:
            raise CompCertEvidenceFactoryError(
                f"{rule.name} top theorem is not bound to its CompCert "
                f"receipts: {error}"
            ) from error
    cris_root = output_dir / "cris"
    cris_root.mkdir(parents=True, exist_ok=True)
    itrees_root = output_dir / "itreeS"
    itrees_root.mkdir(parents=True, exist_ok=True)
    framework_source_root = project_root / "CRIS/theories"
    if not framework_source_root.is_dir():
        raise CompCertEvidenceFactoryError(
            "CRIS framework source root is missing: "
            f"{framework_source_root}"
        )

    import_pattern = re.compile(
        r"^\s*From\s+((?:CRIS|ITreeS)(?:\.[A-Za-z0-9_']+)*)\s+"
        r"Require\s+(?:Import|Export)\s+(.*?)\.\s*$",
        re.DOTALL | re.MULTILINE,
    )
    module_pattern = re.compile(
        r"[A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)*"
    )
    source_overrides: dict[tuple[str, str], str] = {}
    if rule_evidence is not None:
        for module_source in rule_evidence.project_module_sources:
            key = (module_source.logical_prefix, module_source.module)
            if key in source_overrides:
                raise CompCertEvidenceFactoryError(
                    "duplicate source-derived CRIS module in CompCert bundle: "
                    + ".".join((*key[0].split("."), key[1]))
                )
            if (
                sha256(module_source.source.encode()).hexdigest()
                != module_source.source_sha256
            ):
                raise CompCertEvidenceFactoryError(
                    "source-derived CRIS module digest changed before staging: "
                    + ".".join((*key[0].split("."), key[1]))
                )
            source_overrides[key] = module_source.source
    staged: dict[tuple[str, str], Path] = {}
    visiting: set[tuple[str, str]] = set()
    compile_order: list[Path] = []

    def project_imports(source: str) -> tuple[tuple[str, str], ...]:
        imports: list[tuple[str, str]] = []
        for match in import_pattern.finditer(source):
            prefix = match.group(1)
            imports.extend(
                (prefix, module)
                for module in module_pattern.findall(match.group(2))
            )
        return tuple(imports)

    def canonical_module(prefix: str, module: str) -> Path:
        logical_parts = prefix.split(".")[1:]
        module_parts = module.split(".")
        relative_source = (
            Path(*logical_parts, *module_parts[:-1])
            / f"{module_parts[-1]}.v"
        )
        if prefix.split(".")[0] == "ITreeS":
            return project_root / "CRIS/itreeS" / relative_source
        candidates = (
            project_root / "sequential" / relative_source,
            framework_source_root / relative_source,
            project_root / "CRIS/library" / relative_source,
            project_root / "CRIS/extract" / relative_source,
        )
        return next((path for path in candidates if path.is_file()), candidates[0])

    def stage_module(prefix: str, module: str) -> None:
        key = (prefix, module)
        if key in staged:
            return
        if key in visiting:
            raise CompCertEvidenceFactoryError(
                "cyclic CRIS Rocq import while staging CompCert proof: "
                + ".".join((*prefix.split("."), module))
            )
        override_source = source_overrides.get(key)
        canonical = canonical_module(prefix, module)
        if override_source is None and not canonical.is_file():
            # Imports from Iris, stdpp, ITree, and the Rocq standard library
            # are installed dependencies.  Only CRIS-prefixed project source
            # belongs in this isolated closure.
            return
        visiting.add(key)
        source = (
            override_source
            if override_source is not None
            else canonical.read_text()
        )
        for dependency_prefix, dependency_module in project_imports(source):
            stage_module(dependency_prefix, dependency_module)
        visiting.remove(key)
        logical_root = prefix.split(".")[0]
        module_parts = module.split(".")
        relative_source = (
            Path(*prefix.split(".")[1:], *module_parts[:-1])
            / f"{module_parts[-1]}.v"
        )
        destination_root = (
            itrees_root if logical_root == "ITreeS" else cris_root
        )
        staged_source = destination_root / relative_source
        staged_source.parent.mkdir(parents=True, exist_ok=True)
        if override_source is None:
            shutil.copyfile(canonical, staged_source)
        else:
            staged_source.write_text(override_source)
        staged[key] = staged_source
        compile_order.append(staged_source)

    generated_imports = project_imports(generated_source)
    binary_construction_key = (
        "CRIS.cpython_binary_extend.generated",
        "BinaryOpExtendConstructionExtracted",
    )
    if (
        binary_construction_key in generated_imports
        and binary_construction_key not in source_overrides
    ):
        raise CompCertEvidenceFactoryError(
            "binary-extend CompCert theorem requires the source-specific "
            "construction module carried by its rule evidence"
        )
    for prefix, module in generated_imports:
        stage_module(prefix, module)

    specialization_source = staged.get(
        ("CRIS.cpython_common", "Specialization")
    )
    if specialization_source is None:
        raise CompCertEvidenceFactoryError(
            "generated theorem does not import the specialization schema"
        )
    closure_digest = sha256()
    closure_digest.update(toolchain.version.encode())
    closure_digest.update(sha256(toolchain.coqc.read_bytes()).digest())
    for dependency_source in compile_order:
        closure_digest.update(
            str(dependency_source.relative_to(output_dir)).encode()
        )
        closure_digest.update(dependency_source.read_bytes())
    closure_sha256 = closure_digest.hexdigest()
    closure_marker = output_dir / ".cris-compcert-closure.sha256"
    # Distinct logical import spellings can resolve to the same staged source
    # path (for example through a re-exported CRIS module).  The traversal
    # order remains part of the closure receipt above, but a physical Rocq
    # source/kernel must be compiled and cached only once.
    unique_compile_order = tuple(dict.fromkeys(compile_order))
    dependency_kernels = tuple(
        (
            dependency_source.relative_to(output_dir),
            dependency_source.with_suffix(".vo"),
        )
        for dependency_source in unique_compile_order
    )
    closure_ready = (
        closure_marker.is_file()
        and closure_marker.read_text().strip() == closure_sha256
        and all(
            kernel.is_file() for _, kernel in dependency_kernels
        )
    )

    cache_root = Path(os.environ.get(
        "CRIS_COMPCERT_CLOSURE_CACHE",
        str(Path(tempfile.gettempdir()) / "cris-compcert-closure-cache"),
    )).resolve()
    cache_entry = cache_root / closure_sha256
    cache_manifest = cache_entry / "vo-sha256.manifest"

    def cached_closure_valid() -> bool:
        if not cache_manifest.is_file():
            return False
        expected = {
            str(relative.with_suffix(".vo"))
            for relative, _ in dependency_kernels
        }
        observed: dict[str, str] = {}
        for line in cache_manifest.read_text().splitlines():
            digest, separator, relative = line.partition("  ")
            if (
                not separator
                or len(digest) != 64
                or (
                    relative in observed
                    and observed[relative] != digest
                )
            ):
                return False
            observed[relative] = digest
        if set(observed) != expected:
            return False
        return all(
            (cache_entry / relative).is_file()
            and sha256((cache_entry / relative).read_bytes()).hexdigest()
            == digest
            for relative, digest in observed.items()
        )

    if not closure_ready and cached_closure_valid():
        for relative_source, kernel in dependency_kernels:
            cached_kernel = cache_entry / relative_source.with_suffix(".vo")
            kernel.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cached_kernel, kernel)
        closure_marker.write_text(closure_sha256 + "\n")
        closure_ready = True

    if not closure_ready:
        for dependency_source in unique_compile_order:
            _run(
                [
                    str(toolchain.coqc),
                    "-Q", str(cris_root), "CRIS",
                    "-Q", str(itrees_root), "ITreeS",
                    "-Q", str(common_dir), "CRISCompCert",
                    "-Q", str(generated_dir), "ClightGenerated",
                    str(dependency_source),
                ],
                cwd=output_dir,
            )
        closure_marker.write_text(closure_sha256 + "\n")
        cache_entry.mkdir(parents=True, exist_ok=True)
        manifest_lines: list[str] = []
        for relative_source, kernel in dependency_kernels:
            if not kernel.is_file():
                raise CompCertEvidenceFactoryError(
                    "isolated CRIS closure did not produce a kernel artifact: "
                    + str(relative_source.with_suffix(".vo"))
                )
            relative_kernel = relative_source.with_suffix(".vo")
            cached_kernel = cache_entry / relative_kernel
            cached_kernel.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(kernel, cached_kernel)
            manifest_lines.append(
                sha256(cached_kernel.read_bytes()).hexdigest()
                + "  "
                + str(relative_kernel)
            )
        temporary_manifest = cache_entry / (
            f"vo-sha256.manifest.pending-{os.getpid()}"
        )
        temporary_manifest.write_text("\n".join(manifest_lines) + "\n")
        temporary_manifest.replace(cache_manifest)
    specialization_kernel = specialization_source.with_suffix(".vo")
    if not specialization_kernel.is_file():
        raise CompCertEvidenceFactoryError(
            "isolated Specialization.v did not produce a kernel artifact"
        )

    source_path = output_dir / f"{rule.name}CompCertExtracted.v"
    source_path.write_text(generated_source)
    axioms = _run(
        [
            str(toolchain.coqc),
            "-Q", str(cris_root), "CRIS",
            "-Q", str(itrees_root), "ITreeS",
            "-Q", str(common_dir), "CRISCompCert",
            "-Q", str(generated_dir), "ClightGenerated",
            str(source_path),
        ],
        cwd=output_dir,
        allowed_axioms=ALLOWED_FINAL_SPECIALIZATION_AXIOMS,
        axiom_context="final CRIS contextual specialization proof",
    )
    kernel_path = source_path.with_suffix(".vo")
    if not kernel_path.is_file():
        raise CompCertEvidenceFactoryError(
            "generated CompCert specialization did not produce a kernel artifact"
        )

    def file_sha256(path: Path) -> str:
        return sha256(path.read_bytes()).hexdigest()

    receipt_dependency_path: Path | None = None
    if receipt_audit is not None:
        receipt_dependency_path = write_compcert_receipt_dependency_sidecar(
            output_dir=output_dir,
            rule_name=rule.name,
            audit=receipt_audit,
            generated_source_path=source_path,
            generated_kernel_path=kernel_path,
        )

    return CompCertSpecializationArtifact(
        source_path=source_path,
        kernel_path=kernel_path,
        specialization_source_path=specialization_source,
        specialization_kernel_path=specialization_kernel,
        source_sha256=file_sha256(source_path),
        kernel_sha256=file_sha256(kernel_path),
        specialization_source_sha256=file_sha256(specialization_source),
        specialization_kernel_sha256=file_sha256(specialization_kernel),
        rocq_axioms=axioms,
        receipt_dependency_path=receipt_dependency_path,
        receipt_dependency_sha256=(
            None
            if receipt_audit is None
            else receipt_audit.dependency_sha256
        ),
        receipt_dependency_root=(
            None if receipt_audit is None else receipt_audit.root_theorem
        ),
        receipt_paths=(
            () if receipt_audit is None else receipt_audit.receipt_paths
        ),
    )
