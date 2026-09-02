"""Build guard-directed source-to-Clight observational contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .compcert_bridge import (
    CompactBinaryClightEvidence,
    CompCertToolchain,
    ConsumingFloatBinaryClightEvidence,
    FloatBinaryClightEvidence,
    GuardSelectedCallPeriodicClightEvidence,
    GuardSelectedNonPythonCallClightEvidence,
    GuardSelectedIndexedSequenceClightEvidence,
    GuardSelectedLoadGlobalClightEvidence,
    GuardSelectedLoadAttrClightEvidence,
    GuardSelectedControlTransferClightEvidence,
    GuardSelectedStoreAttrClightEvidence,
    GuardSelectedStoreSubscrClightEvidence,
    GuardSelectedSequenceUnpackClightEvidence,
    GuardSelectedNormalizedBinaryClightEvidence,
    GuardSelectedOpaqueBinaryCallClightEvidence,
    GuardedUnaryClightEvidence,
    IntTruthClightEvidence,
    SingletonTruthClightEvidence,
    UnicodeAddClightEvidence,
    UnicodeInplaceAddClightEvidence,
)
from .compcert_evidence_factory import (
    CompCertEvidenceFactoryError,
    build_guard_selected_compcert_evidence,
    compile_compcert_specialization_artifact,
)
from .extractor import analyze_cpython, extract_from_session
from .installations import build_installation_report
from .call_capability_construction import (
    build_builtin_fast_call_construction_report,
)
from .call_non_python_component_construction import (
    build_non_python_general_call_construction_report,
)
from .control_flow_component_construction import (
    build_control_flow_construction_report,
)
from .templates import instantiate_rocq
from .templates.evidence import (
    always_true_construction_evidence,
    call_builtin_construction_evidence,
    call_non_python_construction_evidence,
    comparison_evidence,
    control_transfer_construction_evidence,
    generic_operation_evidence,
    subscript_evidence,
    store_subscr_construction_evidence,
    truthiness_evidence,
    unpack_sequence_evidence,
    unicode_add_construction_evidence,
)
from .store_subscr_component_construction import (
    build_store_subscr_construction_report,
)
from .unpack_installation import build_unpack_installation_report
from .unicode_add_construction import build_unicode_add_construction_report
from .to_bool_construction import (
    build_to_bool_always_true_construction_report,
)
from .unicode_inplace_observation_ir import (
    UNICODE_INPLACE_RESOURCE_OUTCOME_SCOPE,
)


DEFAULT_RULES = (
    "BINARY_OP_ADD_INT",
    "BINARY_OP_SUBTRACT_INT",
    "BINARY_OP_MULTIPLY_INT",
)

def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "derive guard-directed fast/generic C observation contracts via "
            "CompCert Clight; arithmetic, opaque shared leaves, direct "
            "actions, and guarded truth results are selected from source shape"
        )
    )
    parser.add_argument("--cpython-root", type=Path, required=True)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--rule",
        action="append",
        help=(
            "rule to prove (repeatable; source shape, rather than this CLI, "
            "decides whether a CompCert observation is supported; defaults "
            "to the integer binary rules)"
        ),
    )
    parser.add_argument("--clightgen", type=Path)
    parser.add_argument("--coqc", type=Path)
    parser.add_argument(
        "--evidence-only",
        action="store_true",
        help="do not render the CRIS specialization proof that consumes the certificate",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    cpython_root = arguments.cpython_root.resolve()
    project_root = arguments.project_root.resolve()
    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    toolchain = CompCertToolchain.discover(
        clightgen=arguments.clightgen,
        coqc=arguments.coqc,
    )
    session = analyze_cpython(cpython_root)
    installations = build_installation_report(cpython_root)
    names = tuple(arguments.rule or DEFAULT_RULES)
    rules = tuple(extract_from_session(session, name) for name in names)
    receipts: list[dict[str, object]] = []
    for rule in rules:
        generic_evidence = None
        truth_evidence = None
        direct_subscript_evidence = None
        construction_evidence = None
        compare_evidence = None
        unpack_evidence = None
        if rule.family == "TO_BOOL":
            if (
                rule.fast_action.kind == "macro"
                and "tp_version_tag" in rule.fast_action.body
                and "PyStackRef_True" in rule.fast_action.body
            ):
                construction_report = (
                    build_to_bool_always_true_construction_report(cpython_root)
                )
                construction_evidence = always_true_construction_evidence(
                    rule, construction_report
                )
            else:
                truth_evidence = truthiness_evidence(rule, installations)
        elif rule.family == "BINARY_OP":
            generic_evidence = generic_operation_evidence(rule, installations)
            if generic_evidence.operation == "subscript":
                direct_subscript_evidence = subscript_evidence(
                    rule, installations
                )
            if (
                "PyUnicode_Concat" in rule.fast_action.body
                or "PyUnicode_Append" in rule.fast_action.body
            ):
                construction_report = build_unicode_add_construction_report(
                    cpython_root
                )
                construction_evidence = unicode_add_construction_evidence(
                    rule, construction_report
                )
        elif rule.family == "CALL":
            if (
                rule.fast_action.helper is None
                and "VectorCall" in rule.fast_action.body
            ):
                construction_report = (
                    build_non_python_general_call_construction_report(
                        cpython_root
                    )
                )
                construction_evidence = call_non_python_construction_evidence(
                    rule, construction_report
                )
            else:
                construction_report = (
                    build_builtin_fast_call_construction_report(cpython_root)
                )
                construction_evidence = call_builtin_construction_evidence(
                    rule, construction_report
                )
        elif rule.family == "COMPARE_OP":
            compare_evidence = comparison_evidence(rule, installations)
        elif rule.family == "UNPACK_SEQUENCE":
            unpack_evidence = unpack_sequence_evidence(
                rule, build_unpack_installation_report(cpython_root)
            )
        elif rule.family == "STORE_SUBSCR":
            construction_evidence = store_subscr_construction_evidence(
                rule,
                build_store_subscr_construction_report(cpython_root),
            )
        elif rule.family in {"JUMP_BACKWARD", "RESUME"}:
            construction_evidence = control_transfer_construction_evidence(
                rule,
                build_control_flow_construction_report(cpython_root),
            )
        else:
            raise CompCertEvidenceFactoryError(
                f"{rule.name} has no supported CompCert source shape"
            )
        rule_output = output / rule.name
        bundle = build_guard_selected_compcert_evidence(
            cpython_root=cpython_root,
            project_root=project_root,
            rule=rule,
            installation_report=installations,
            output_dir=rule_output,
            toolchain=toolchain,
            generic_evidence=generic_evidence,
            truth_evidence=truth_evidence,
            subscript_evidence=direct_subscript_evidence,
            construction_evidence=construction_evidence,
            comparison_evidence=compare_evidence,
            unpack_evidence=unpack_evidence,
        )
        generic_path = bundle.generic_path
        evidence = bundle.evidence
        evidence_path = rule_output / "CompCertEvidence.json"
        evidence_path.write_text(
            json.dumps(evidence.to_dict(), indent=2, sort_keys=True) + "\n"
        )
        generated_path: Path | None = None
        generated_kernel_path: Path | None = None
        generated_kernel_sha256: str | None = None
        generated_rocq_axioms: tuple[str, ...] = ()
        receipt_dependency_path: Path | None = None
        receipt_dependency_sha256: str | None = None
        receipt_dependency_root: str | None = None
        receipt_paths: tuple[tuple[str, str, tuple[str, ...]], ...] = ()
        if not arguments.evidence_only:
            generated = instantiate_rocq(
                rule,
                generic_evidence=generic_evidence,
                truth_evidence=truth_evidence,
                unpack_evidence=unpack_evidence,
                comparison_evidence=compare_evidence,
                subscript_evidence=direct_subscript_evidence,
                construction_evidence=construction_evidence,
                installation_report=installations,
                compcert_evidence=evidence,
                # Audit condition: helper semantics are certificate-derived
                # when a helper exists; direct actions consume the relational
                # C certificate without inventing a helper contract.
                helper_contracts=(),
                generic_path_ir=generic_path,
            )
            compiled = compile_compcert_specialization_artifact(
                project_root=project_root,
                output_dir=rule_output,
                rule=rule,
                generated_source=generated,
                toolchain=toolchain,
                rule_evidence=bundle,
            )
            generated_path = compiled.source_path
            generated_kernel_path = compiled.kernel_path
            generated_kernel_sha256 = compiled.kernel_sha256
            generated_rocq_axioms = compiled.rocq_axioms
            receipt_dependency_path = compiled.receipt_dependency_path
            receipt_dependency_sha256 = compiled.receipt_dependency_sha256
            receipt_dependency_root = compiled.receipt_dependency_root
            receipt_paths = compiled.receipt_paths
        receipts.append(
            {
                "rule": rule.name,
                "helper": evidence.helper,
                "operation": evidence.operation,
                "evidence_id": evidence.evidence_id,
                "evidence": str(evidence_path),
                "generated_rocq": (
                    None if generated_path is None else str(generated_path)
                ),
                "generated_rocq_kernel": (
                    None
                    if generated_kernel_path is None
                    else str(generated_kernel_path)
                ),
                "generated_rocq_kernel_sha256": generated_kernel_sha256,
                "generated_rocq_axioms": list(generated_rocq_axioms),
                "receipt_dependency": (
                    None
                    if receipt_dependency_path is None
                    else str(receipt_dependency_path)
                ),
                "receipt_dependency_sha256": receipt_dependency_sha256,
                "receipt_dependency_root": receipt_dependency_root,
                "receipt_paths": receipt_paths,
                "status": evidence.status,
                "helper_contract_origin": (
                    "not-applicable-relational-c-evidence"
                    if isinstance(
                        evidence,
                        (
                            FloatBinaryClightEvidence,
                            ConsumingFloatBinaryClightEvidence,
                            GuardSelectedCallPeriodicClightEvidence,
                            GuardSelectedNonPythonCallClightEvidence,
                            GuardSelectedIndexedSequenceClightEvidence,
                            GuardSelectedLoadGlobalClightEvidence,
                            GuardSelectedLoadAttrClightEvidence,
                            GuardSelectedControlTransferClightEvidence,
                            GuardSelectedStoreAttrClightEvidence,
                            GuardSelectedStoreSubscrClightEvidence,
                            GuardSelectedSequenceUnpackClightEvidence,
                            GuardSelectedNormalizedBinaryClightEvidence,
                            GuardSelectedOpaqueBinaryCallClightEvidence,
                            UnicodeAddClightEvidence,
                            UnicodeInplaceAddClightEvidence,
                            IntTruthClightEvidence,
                            SingletonTruthClightEvidence,
                            GuardedUnaryClightEvidence,
                        ),
                    )
                    else "compcert-derived"
                ),
                "human_helper_contracts_used": [],
                "generic_scope": "guard-selected-path-only",
                "guarded_unary_observation_ir": (
                    {
                        "grammar_id": (
                            evidence.guarded_unary_observation_ir_grammar_id
                        ),
                        "semantic_sha256": (
                            evidence.guarded_unary_observation_ir_semantic_sha256
                        ),
                        "binding_sha256": (
                            evidence.guarded_unary_observation_ir_binding_sha256
                        ),
                        "term_kind": (
                            evidence.guarded_unary_observation_term_kind
                        ),
                        "term_sha256": (
                            evidence.guarded_unary_observation_term_sha256
                        ),
                        "context_frontier_count": len(
                            evidence.guarded_unary_observation_ir
                            .context_frontier_bindings
                        ),
                        "context_frontier_bindings": [
                            list(binding)
                            for binding in (
                                evidence.guarded_unary_observation_ir
                                .context_frontier_bindings
                            )
                        ],
                    }
                    if isinstance(
                        evidence,
                        (
                            IntTruthClightEvidence,
                            SingletonTruthClightEvidence,
                            GuardedUnaryClightEvidence,
                        ),
                    )
                    else None
                ),
                "natural_measure_source_profile": (
                    {
                        "profile_id": (
                            evidence.natural_measure_source_profile.profile_id
                        ),
                        "semantic_sha256": (
                            evidence.natural_measure_source_profile
                            .semantic_sha256
                        ),
                        "invariant_kind": (
                            evidence.natural_measure_source_profile
                            .invariant_kind
                        ),
                        "reader_symbol": (
                            evidence.natural_measure_source_profile
                            .reader_symbol
                        ),
                        "logical_representation": (
                            evidence.natural_measure_source_profile
                            .logical_representation
                        ),
                        "source_bindings": [
                            list(binding)
                            for binding
                            in evidence.natural_measure_source_profile
                            .source_bindings
                        ],
                        "rocq_postlude_congruence_theorem": (
                            evidence.rocq_postlude_congruence_theorem
                        ),
                    }
                    if isinstance(evidence, GuardedUnaryClightEvidence)
                    and evidence.natural_measure_source_profile is not None
                    else None
                ),
                "singleton_measure_source_profile": (
                    {
                        "profile_id": (
                            evidence.singleton_measure_source_profile
                            .profile_id
                        ),
                        "semantic_sha256": (
                            evidence.singleton_measure_source_profile
                            .semantic_sha256
                        ),
                        "invariant_kind": (
                            evidence.singleton_measure_source_profile
                            .invariant_kind
                        ),
                        "observer_encoding": (
                            evidence.singleton_measure_source_profile
                            .observer_encoding
                        ),
                        "logical_representation": (
                            evidence.singleton_measure_source_profile
                            .logical_representation
                        ),
                        "source_bindings": [
                            list(binding)
                            for binding
                            in evidence.singleton_measure_source_profile
                            .source_bindings
                        ],
                        "rocq_postlude_congruence_theorem": (
                            evidence.rocq_postlude_congruence_theorem
                        ),
                    }
                    if isinstance(evidence, GuardedUnaryClightEvidence)
                    and evidence.singleton_measure_source_profile is not None
                    else None
                ),
                "generated_unary_cleanup_normalization_profile": (
                    {
                        "profile_id": (
                            evidence.cleanup_normalization_profile.profile_id
                        ),
                        "semantic_sha256": (
                            evidence.cleanup_normalization_profile
                            .semantic_sha256
                        ),
                        "normalization_kind": (
                            evidence.cleanup_normalization_profile
                            .normalization_kind
                        ),
                        "normalization_precondition": (
                            evidence.cleanup_normalization_profile
                            .normalization_precondition
                        ),
                        "fast_source_symbols": list(
                            evidence.cleanup_normalization_profile
                            .fast_source_symbols
                        ),
                        "generic_source_symbols": list(
                            evidence.cleanup_normalization_profile
                            .generic_source_symbols
                        ),
                        "specialized_destructor": (
                            evidence.cleanup_normalization_profile
                            .specialized_destructor
                        ),
                        "canonical_external_atom": (
                            evidence.cleanup_normalization_profile
                            .canonical_external_atom
                        ),
                        "observable_event_count": (
                            evidence.cleanup_normalization_profile
                            .fast_observable_event_count
                        ),
                        "source_bindings": [
                            list(binding)
                            for binding in (
                                evidence.cleanup_normalization_profile
                                .source_bindings
                            )
                        ],
                    }
                    if isinstance(evidence, GuardedUnaryClightEvidence)
                    else None
                ),
                "generated_unary_stack_commit_normalization_profile": (
                    {
                        "profile_id": (
                            evidence.stack_commit_normalization_profile
                            .profile_id
                        ),
                        "semantic_sha256": (
                            evidence.stack_commit_normalization_profile
                            .semantic_sha256
                        ),
                        "normalization_kind": (
                            evidence.stack_commit_normalization_profile
                            .normalization_kind
                        ),
                        "fast_stack_memory_realization": (
                            evidence.stack_commit_normalization_profile
                            .fast_stack_memory_realization
                        ),
                        "generic_stack_memory_realization": (
                            evidence.stack_commit_normalization_profile
                            .generic_stack_memory_realization
                        ),
                        "commit_projection": (
                            evidence.stack_commit_normalization_profile
                            .commit_projection
                        ),
                        "canonical_external_atom": (
                            evidence.stack_commit_normalization_profile
                            .canonical_external_atom
                        ),
                        "observable_event_count": (
                            evidence.stack_commit_normalization_profile
                            .fast_observable_event_count
                        ),
                        "selected_generic_error_mode": (
                            evidence.stack_commit_normalization_profile
                            .selected_generic_error_mode
                        ),
                        "error_unreachability_basis": (
                            evidence.stack_commit_normalization_profile
                            .error_unreachability_basis
                        ),
                        "stackref_observation_source_profile": {
                            "profile_id": (
                                evidence.stack_commit_normalization_profile
                                .stackref_observation_source_profile.profile_id
                            ),
                            "semantic_sha256": (
                                evidence.stack_commit_normalization_profile
                                .stackref_observation_source_profile.semantic_sha256
                            ),
                            "configured_build": (
                                evidence.stack_commit_normalization_profile
                                .stackref_observation_source_profile.configured_build
                            ),
                            "pointer_bits": (
                                evidence.stack_commit_normalization_profile
                                .stackref_observation_source_profile.pointer_bits
                            ),
                        },
                        "observed_stack_cell_c_type": (
                            evidence.stack_commit_normalization_profile
                            .observed_stack_cell_c_type
                        ),
                        "observed_stack_cell_width_bits": (
                            evidence.stack_commit_normalization_profile
                            .observed_stack_cell_width_bits
                        ),
                        "stackref_to_cell_projection": (
                            evidence.stack_commit_normalization_profile
                            .stackref_to_cell_projection
                        ),
                        "stack_memory_observation": (
                            evidence.stack_commit_normalization_profile
                            .stack_memory_observation
                        ),
                        "canonical_bool_stackref_source_bindings": [
                            list(binding)
                            for binding in (
                                evidence.stack_commit_normalization_profile
                                .canonical_bool_stackref_source_bindings
                            )
                        ],
                        "canonical_bool_stackref_observation": (
                            evidence.stack_commit_normalization_profile
                            .canonical_bool_stackref_observation
                        ),
                        "frame_stack_pointer_source_profile": {
                            "profile_id": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile.profile_id
                            ),
                            "semantic_sha256": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile.semantic_sha256
                            ),
                            "source_variant": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile.source_variant
                            ),
                            "validity_protocol": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile.validity_protocol
                            ),
                            "clight_lowering_kind": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile
                                .clight_lowering_kind
                            ),
                            "clight_contract_scope": (
                                evidence.stack_commit_normalization_profile
                                .frame_stack_pointer_source_profile
                                .clight_contract_scope
                            ),
                        },
                        "fast_cleanup_frame_sync_kind": (
                            evidence.stack_commit_normalization_profile
                            .fast_cleanup_frame_sync_kind
                        ),
                        "fast_cleanup_frame_stack_offset": (
                            evidence.stack_commit_normalization_profile
                            .fast_cleanup_frame_stack_offset
                        ),
                        "fast_cleanup_frame_top_kind": (
                            evidence.stack_commit_normalization_profile
                            .fast_cleanup_frame_top_kind
                        ),
                        "generic_cleanup_frame_sync_kind": (
                            evidence.stack_commit_normalization_profile
                            .generic_cleanup_frame_sync_kind
                        ),
                        "generic_cleanup_frame_stack_offset": (
                            evidence.stack_commit_normalization_profile
                            .generic_cleanup_frame_stack_offset
                        ),
                        "generic_cleanup_frame_top_kind": (
                            evidence.stack_commit_normalization_profile
                            .generic_cleanup_frame_top_kind
                        ),
                        "cleanup_frame_context_relation": (
                            evidence.stack_commit_normalization_profile
                            .cleanup_frame_context_relation
                        ),
                        "cleanup_frame_context_obligations": list(
                            evidence.stack_commit_normalization_profile
                            .cleanup_frame_context_obligations
                        ),
                        "cleanup_frame_adequacy_status": (
                            evidence.stack_commit_normalization_profile
                            .cleanup_frame_adequacy_status
                        ),
                        "clight_slice_sha256": (
                            evidence.stack_commit_slice_sha256
                        ),
                        "clight_ast_sha256": (
                            evidence.stack_commit_clight_ast_sha256
                        ),
                        "rocq_certificate_module": (
                            evidence.stack_commit_rocq_certificate_module
                        ),
                        "rocq_certificate_sha256": (
                            evidence.stack_commit_rocq_certificate_sha256
                        ),
                        "rocq_execution_theorem": (
                            evidence.rocq_stack_commit_execution_theorem
                        ),
                        "rocq_frame_publication_theorem": (
                            evidence.rocq_frame_publication_execution_theorem
                        ),
                    }
                    if isinstance(evidence, GuardedUnaryClightEvidence)
                    else None
                ),
                "resource_observation_policy": (
                    (
                        "explicit-guard-selected-generic-resource-"
                        "precondition:"
                        + "|".join(evidence.resource_preconditions)
                    )
                    if isinstance(
                        evidence,
                        GuardSelectedNormalizedBinaryClightEvidence,
                    )
                    else (
                        evidence.resource_observation_policy
                        if isinstance(
                            evidence,
                            (
                                CompactBinaryClightEvidence,
                                ConsumingFloatBinaryClightEvidence,
                                UnicodeInplaceAddClightEvidence,
                            ),
                        )
                        else None
                    )
                ),
                "unicode_inplace_observation_ir": (
                    {
                        "observation_model_id": evidence.observation_model_id,
                        "fast_semantic_sha256": (
                            evidence.fast_observation_ir.semantic_sha256()
                        ),
                        "generic_semantic_sha256": (
                            evidence.generic_observation_ir.semantic_sha256()
                        ),
                        "macro_effect_semantic_sha256": (
                            evidence.macro_effect_semantic_sha256
                        ),
                        "error_observation_policy": (
                            evidence.error_observation_policy
                        ),
                        "source_normalization_profile": (
                            evidence.source_normalization_profile
                        ),
                        "guarded_route_profile": (
                            evidence.guarded_route_profile
                        ),
                        "generic_selector_cases": list(
                            evidence.generic_selector_cases
                        ),
                        "selector_provider_bindings": [
                            list(binding)
                            for binding in evidence.selector_provider_bindings
                        ],
                        "runtime_guard_source_bindings": [
                            {
                                "uop": uop,
                                "offsets": list(offsets),
                                "source_file": source_file,
                                "source_line": source_line,
                                "sha256": content_hash,
                            }
                            for (
                                uop,
                                offsets,
                                source_file,
                                source_line,
                                content_hash,
                            ) in evidence.runtime_guard_source_bindings
                        ],
                        "compiled_projection_profile": (
                            evidence.compiled_projection_profile
                        ),
                        "resource_outcome_scope": (
                            UNICODE_INPLACE_RESOURCE_OUTCOME_SCOPE
                        ),
                        "resize_allocator_ir": (
                            evidence.resize_allocator_ir.semantic_payload()
                        ),
                        "resize_allocator_source_bindings": [
                            {
                                "symbol": symbol,
                                "source_file": source_file,
                                "start_line": start_line,
                                "end_line": end_line,
                                "sha256": content_hash,
                            }
                            for (
                                symbol,
                                source_file,
                                start_line,
                                end_line,
                                content_hash,
                            ) in evidence.resize_allocator_source_bindings
                        ],
                        "temporary_environment_observation_policy": (
                            "final-temporaries-existentially-erased"
                        ),
                        "length_projection_semantic_sha256": (
                            evidence.length_projection_semantic_sha256
                        ),
                        "fast_length_projection": (
                            evidence.fast_length_projection_ir.semantic_payload()
                        ),
                        "generic_length_projection": (
                            evidence.generic_length_projection_ir.semantic_payload()
                        ),
                        "canonical_length_projection": (
                            evidence.canonical_length_projection_ir.semantic_payload()
                        ),
                        "segment_projection_semantic_sha256": (
                            evidence.segment_projection_semantic_sha256
                        ),
                        "fast_segment_projection": (
                            evidence.fast_segment_projection_ir.semantic_payload()
                        ),
                        "generic_segment_projection": (
                            evidence.generic_segment_projection_ir.semantic_payload()
                        ),
                        "canonical_segment_projection": (
                            evidence.canonical_segment_projection_ir.semantic_payload()
                        ),
                        "copy_kernel_semantic_sha256": (
                            evidence.copy_kernel_semantic_sha256
                        ),
                        "copy_kernel": (
                            evidence.copy_kernel_ir.semantic_payload()
                        ),
                        "canonical_copy_kernel": (
                            evidence.canonical_copy_kernel_ir.semantic_payload()
                        ),
                        "unicode_data_layout_semantic_sha256": (
                            evidence.unicode_data_layout_semantic_sha256
                        ),
                        "unicode_data_layout": (
                            evidence.unicode_data_layout_ir.semantic_payload()
                        ),
                        "canonical_unicode_data_layout": (
                            evidence.canonical_unicode_data_layout_ir.semantic_payload()
                        ),
                        "unicode_data_layout_source_bindings": [
                            {
                                "source_file": source_file,
                                "role": role,
                                "start_line": start_line,
                                "end_line": end_line,
                                "sha256": content_hash,
                            }
                            for (
                                source_file,
                                role,
                                start_line,
                                end_line,
                                content_hash,
                            ) in evidence.unicode_data_layout_source_bindings
                        ],
                        "unicode_host_abi_receipt": (
                            evidence.unicode_host_abi_receipt.to_dict()
                        ),
                        "unicode_abi_sizes_theorem": (
                            evidence.rocq_unicode_abi_sizes_theorem
                        ),
                        "unicode_abi_offsets_theorem": (
                            evidence.rocq_unicode_abi_offsets_theorem
                        ),
                        "unicode_state_bit_layout_theorem": (
                            evidence.rocq_unicode_state_bit_layout_theorem
                        ),
                        "unicode_abi_adequacy_theorem": (
                            evidence.rocq_unicode_abi_adequacy_theorem
                        ),
                        "fast_generic_bodies_distinct_theorem": (
                            evidence.rocq_fast_generic_bodies_distinct_theorem
                        ),
                        "fast_canonical_relational_theorem": (
                            evidence.rocq_fast_canonical_relational_theorem
                        ),
                        "generic_canonical_identity_theorem": (
                            evidence.rocq_generic_canonical_identity_theorem
                        ),
                        "layout_relational_theorem": (
                            evidence.rocq_layout_relational_theorem
                        ),
                        "copy_kernel_relational_theorem": (
                            evidence.rocq_copy_kernel_relational_theorem
                        ),
                        "copy_cell_pairs": [
                            list(pair) for pair in evidence.copy_cell_pairs
                        ],
                        "copy_cell_relational_theorem": (
                            evidence.rocq_copy_cell_relational_theorem
                        ),
                        "copy_cell_execution_theorem": (
                            evidence.rocq_copy_cell_execution_theorem
                        ),
                        "copy_four_pairs": [
                            list(pair) for pair in evidence.copy_four_pairs
                        ],
                        "copy_four_pointer_profile": (
                            evidence.copy_four_pointer_profile
                        ),
                        "copy_four_object_profile": (
                            evidence.copy_four_object_profile
                        ),
                        "copy_loop_profile": evidence.copy_loop_profile,
                        "copy_same_kind_profile": (
                            evidence.copy_same_kind_profile
                        ),
                        "copy_four_execution_precondition": (
                            evidence.rocq_copy_four_execution_precondition
                        ),
                        "copy_four_relational_theorem": (
                            evidence.rocq_copy_four_relational_theorem
                        ),
                        "copy_four_execution_theorem": (
                            evidence.rocq_copy_four_execution_theorem
                        ),
                        "copy_four_object_relational_theorem": (
                            evidence.rocq_copy_four_object_relational_theorem
                        ),
                        "copy_loop_object_relational_theorem": (
                            evidence.rocq_copy_loop_object_relational_theorem
                        ),
                        "copy_same_kind_object_relational_theorem": (
                            evidence
                            .rocq_copy_same_kind_object_relational_theorem
                        ),
                        "memcpy_identifier": evidence.rocq_memcpy_identifier,
                        "memcpy_globalenv_theorem": (
                            evidence.rocq_memcpy_globalenv_theorem
                        ),
                        "discharged_frontier_contracts": list(
                            evidence.discharged_frontier_contracts
                        ),
                        "remaining_frontier_contracts": list(
                            evidence.frontier_contracts
                        ),
                    }
                    if isinstance(evidence, UnicodeInplaceAddClightEvidence)
                    else None
                ),
                "rocq_common_proof": {
                    "module": evidence.rocq_common_proof_module,
                    "sha256": evidence.rocq_common_proof_sha256,
                },
                "stackref_observation_source_profile": (
                    {
                        "profile_id": (
                            evidence.stackref_observation_source_profile.profile_id
                        ),
                        "semantic_sha256": (
                            evidence.stackref_observation_source_profile.semantic_sha256
                        ),
                        "configured_build": (
                            evidence.stackref_observation_source_profile.configured_build
                        ),
                        "normalized_carrier": (
                            evidence.stackref_observation_source_profile.normalized_carrier
                        ),
                        "constructors": [
                            list(item)
                            for item in evidence.stackref_observation_source_profile.constructors
                        ],
                        "observer": (
                            evidence.stackref_observation_source_profile.observer
                        ),
                        "null_test": (
                            evidence.stackref_observation_source_profile.null_test
                        ),
                        "rocq_contract_theorem": (
                            evidence.stackref_observation_source_profile.rocq_contract_theorem
                        ),
                    }
                    if isinstance(evidence, CompactBinaryClightEvidence)
                    else None
                ),
                "boxer_coupling_source_profile": (
                    {
                        "profile_id": (
                            evidence.boxer_coupling_source_profile.profile_id
                        ),
                        "semantic_sha256": (
                            evidence.boxer_coupling_source_profile.semantic_sha256
                        ),
                        "required_runtime_properties": list(
                            evidence.boxer_coupling_source_profile.required_runtime_properties
                        ),
                        "allocator_dispatch_kind": (
                            evidence.boxer_coupling_source_profile.allocator_dispatch_kind
                        ),
                        "allocator_replacement_api": (
                            evidence.boxer_coupling_source_profile.allocator_replacement_api
                        ),
                        "strict_resource_observation_status": (
                            evidence.boxer_coupling_source_profile.strict_resource_observation_status
                        ),
                        "rocq_transient_failure_counterexample_theorem": (
                            evidence.boxer_coupling_source_profile.rocq_transient_failure_counterexample_theorem
                        ),
                        "normalized_internal_functions": list(
                            evidence.boxer_coupling_source_profile.normalized_internal_functions
                        ),
                        "runtime_atom_mappings": [
                            list(item)
                            for item in evidence.boxer_coupling_source_profile.runtime_atom_mappings
                        ],
                        "remaining_runtime_atoms": list(
                            evidence.common_runtime_atoms
                        ),
                        "remaining_runtime_proof_obligations": list(
                            evidence.common_runtime_proof_obligations
                        ),
                        "strict_runtime_proof_obligations": list(
                            evidence.strict_runtime_proof_obligations
                        ),
                        "classifier_shape_theorems": list(
                            evidence.rocq_classifier_shape_theorems
                        ),
                        "classifier_globalenv_binding_theorems": list(
                            evidence.rocq_classifier_globalenv_binding_theorems
                        ),
                        "small_provider_shape_theorems": list(
                            evidence.rocq_small_provider_shape_theorems
                        ),
                        "small_provider_globalenv_binding_theorems": list(
                            evidence.rocq_small_provider_globalenv_binding_theorems
                        ),
                        "writer_shape_theorems": list(
                            evidence.rocq_writer_shape_theorems
                        ),
                        "writer_globalenv_binding_theorems": list(
                            evidence.rocq_writer_globalenv_binding_theorems
                        ),
                        "writer_layout_receipt_theorems": list(
                            evidence.rocq_writer_layout_receipt_theorems
                        ),
                        "writer_identifier_wellformed_theorems": list(
                            evidence.rocq_writer_identifier_wellformed_theorems
                        ),
                        "writer_internal_memory_contracts": list(
                            evidence.rocq_writer_internal_memory_contracts
                        ),
                        "boxer_shape_theorems": list(
                            evidence.rocq_boxer_shape_theorems
                        ),
                        "boxer_globalenv_binding_theorems": list(
                            evidence.rocq_boxer_globalenv_binding_theorems
                        ),
                        "runtime_atom_globalenv_binding_theorems": list(
                            evidence.rocq_runtime_atom_binding_theorems
                        ),
                    }
                    if isinstance(evidence, CompactBinaryClightEvidence)
                    else None
                ),
                "decoder_source_profile": (
                    {
                        "profile_id": (
                            evidence.decoder_source_profile.profile_id
                        ),
                        "semantic_sha256": (
                            evidence.decoder_source_profile.semantic_sha256
                        ),
                        "assertion_mode": (
                            evidence.decoder_source_profile.assertion_mode
                        ),
                        "object_header_mode": (
                            evidence.decoder_source_profile.object_header_mode
                        ),
                        "object_header_size_bytes": (
                            evidence.decoder_source_profile.object_header_size_bytes
                        ),
                        "long_value_offset_bytes": (
                            evidence.decoder_source_profile.long_value_offset_bytes
                        ),
                        "digit_fields": list(
                            evidence.decoder_source_profile.digit_fields
                        ),
                        "digit_shift_bits": (
                            evidence.decoder_source_profile.digit_shift_bits
                        ),
                        "digit_count_shift_bits": (
                            evidence.decoder_source_profile.digit_count_shift_bits
                        ),
                        "max_observed_digits": (
                            evidence.decoder_source_profile.max_observed_digits
                        ),
                        "normalization_scope": (
                            evidence.decoder_source_profile.normalization_scope
                        ),
                        "input_decoder_role": (
                            evidence.decoder_source_profile.input_decoder_role
                        ),
                        "output_observer_role": (
                            evidence.decoder_source_profile.output_observer_role
                        ),
                        "rocq_shape_theorem": (
                            evidence.rocq_decoder_shape_theorem
                        ),
                        "rocq_memory_purity_theorem": (
                            evidence.rocq_decoder_purity_theorem
                        ),
                        "rocq_result_bound_theorem": (
                            evidence.rocq_result_bound_theorem
                        ),
                        "rocq_release_decoder_shape_theorems": list(
                            evidence.rocq_release_decoder_shape_theorems
                        ),
                        "rocq_output_observer_globalenv_binding_theorem": (
                            evidence.rocq_output_observer_globalenv_binding_theorem
                        ),
                    }
                    if isinstance(evidence, CompactBinaryClightEvidence)
                    else None
                ),
            }
        )
    report = {
        "schema_version": 36,
        "status": "passed",
        "cpython_root": str(cpython_root),
        "compcert_version": toolchain.version,
        "rules": receipts,
    }
    report_path = output / "CompCertBinaryObservationReport.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
