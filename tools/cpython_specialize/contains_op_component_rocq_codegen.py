from __future__ import annotations

from .contains_op_component_construction import (
    CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION,
    CONTAINS_SEMANTIC_PROFILES,
    ContainsOpConstructionReport,
    predicate_path_hash,
)


class ContainsOpConstructionCodegenError(RuntimeError):
    pass


_ROCQ_CONSTRUCTORS = {
    "ContainsDict": "source_dict_path",
    "ContainsSet": "source_set_path",
}


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_contains_op_construction_rocq(
    report: ContainsOpConstructionReport,
) -> str:
    if report.schema_version != CONTAINS_OP_CONSTRUCTION_SCHEMA_VERSION:
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP construction schema changed"
        )
    expected_variants = {
        profile.variant_id for profile in CONTAINS_SEMANTIC_PROFILES
    }
    if (
        not report.installation_paths
        or {path.action.variant_id for path in report.installation_paths}
        != expected_variants
        or len(report.installation_paths) != len(expected_variants)
    ):
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP semantic components changed"
        )
    generic = report.generic_step
    if (
        generic.semantic_kind != "generic-protocol-membership"
        or not {
            "generic-membership-dispatch",
            "exception-boundary",
            "membership-result-normalization",
        } <= set(generic.atomic_contract_ids)
        or not generic.error_no_pop
        or not generic.boolean_xor_oparg
        or not generic.source_effect_semantic_hash
        or not generic.atomic_contract_hash
        or not generic.source_content_hash
        or not generic.interprocedural_dataflow_hash
    ):
        raise ContainsOpConstructionCodegenError(
            "generic CONTAINS_OP typed component changed"
        )

    bindings_by_capability = {}
    for binding in report.source_effect_bindings:
        if not all((
            binding.source_effect_semantic_hash,
            binding.atomic_contract_hash,
            binding.source_content_hash,
            binding.interprocedural_binding_hash,
        )):
            raise ContainsOpConstructionCodegenError(
                "CONTAINS_OP SourceEffectIR hashes are incomplete"
            )
        bindings_by_capability.setdefault(
            binding.capability, []
        ).append(binding)

    constructors = []
    variants = set()
    for path in report.installation_paths:
        action = path.action
        constructor = _ROCQ_CONSTRUCTORS.get(action.rocq_kind)
        minimum_consumers = (
            2 if action.guard_semantic_kind.endswith("-family") else 1
        )
        if (
            constructor is None
            or action.variant_id in variants
            or not path.branch_facts
            or not all(fact.predicate_semantics for fact in path.branch_facts)
            or path.branch_path_hash != predicate_path_hash(path.branch_facts)
            or not action.source_effect_semantic_hash
            or not action.atomic_contract_hash
            or not action.source_content_hash
            or not action.interprocedural_dataflow_hash
            or path.protocol.provider_contract_id
            != action.provider_contract_id
            or path.protocol.type_consumer_count < minimum_consumers
            or not path.protocol.source_effect_semantic_hash
            or not path.protocol.atomic_contract_hash
            or not path.protocol.source_content_hash
            or not path.protocol.interprocedural_dataflow_hash
            or len(
                bindings_by_capability.get(path.binding_capability, ())
            ) != 1
        ):
            raise ContainsOpConstructionCodegenError(
                "CONTAINS_OP selector path changed"
            )
        variants.add(action.variant_id)
        constructors.append(
            f"  | {constructor} : SuccessfulSourcePath {action.rocq_kind}"
        )
    protocol = report.protocol_dispatch
    if not all((
        protocol.reads_sequence_slot,
        protocol.calls_sq_contains,
        protocol.iterator_fallback,
        protocol.dict_direct_and_slot_share_helper,
        protocol.dict_and_frozendict_share_sequence_table,
        protocol.set_slot_delegates_to_direct_helper,
        protocol.set_and_frozenset_share_sequence_table,
    )):
        raise ContainsOpConstructionCodegenError(
            "CONTAINS_OP protocol-dispatch evidence changed"
        )

    constructor_text = "\n".join(constructors) + "."
    target_names = [path.target for path in report.installation_paths]
    install_lines = [path.source_line for path in report.installation_paths]
    action_lines = [path.action.source_line for path in report.installation_paths]
    protocol_lines = [
        path.protocol.provider_source_line
        for path in report.installation_paths
    ]
    return f'''(** Generated from name-independent typed SourceEffectIR
    membership action, protocol-slot, installer, and dataflow evidence.
    Concrete provider names are diagnostic provenance only.
    CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_contains_op Require Import ContainsOp.

Import ListNotations.
Open Scope string_scope.

Module ContainsOpConstructionExtracted.
  Import CPythonContainsOp.

  Definition source_version : string :=
    {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition target_names : list string :=
    {_string_list(target_names)}.
  Definition installation_lines : list nat := {_nat_list(install_lines)}.
  Definition action_lines : list nat := {_nat_list(action_lines)}.
  Definition protocol_provider_lines : list nat :=
    {_nat_list(protocol_lines)}.
  Definition source_effect_semantic_hashes : list string :=
    {_string_list([
        binding.source_effect_semantic_hash
        for binding in report.source_effect_bindings
    ])}.
  Definition atomic_contract_hashes : list string :=
    {_string_list([
        binding.atomic_contract_hash
        for binding in report.source_effect_bindings
    ])}.
  Definition source_content_hashes : list string :=
    {_string_list([
        binding.source_content_hash
        for binding in report.source_effect_bindings
    ])}.
  Definition interprocedural_binding_hashes : list string :=
    {_string_list([
        binding.interprocedural_binding_hash
        for binding in report.source_effect_bindings
    ])}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Inductive SuccessfulSourcePath : ContainsKind -> Prop :=
{constructor_text}

  Record InstalledInput (kind : ContainsKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }}.

  (** Emitted only after checking the typed generic membership action,
      exact-container guard/installer agreement, direct helper contract,
      static sq_contains binding, type-table consumers, cleanup, exception,
      result normalization, and all four SourceEffectIR hashes. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_contains kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_contains kind (installed_state kind input))
        (generic_contains (installed_state kind input)).
  Proof.
    intros kind input Hguard. apply contains_refinement. exact Hguard.
  Qed.
End ContainsOpConstructionExtracted.

Print Assumptions
  ContainsOpConstructionExtracted.source_generic_step_sound.
'''
