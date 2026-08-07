from __future__ import annotations

from .call_purpose_construction import (
    BUILTIN_CLASS,
    CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION,
    ISINSTANCE,
    LIST_APPEND,
    CallPurposeConstructionReport,
    generic_call_evidence_is_supported,
)


class CallPurposeConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_call_purpose_construction_rocq(
    report: CallPurposeConstructionReport,
) -> str:
    if report.schema_version != CALL_PURPOSE_CONSTRUCTION_SCHEMA_VERSION:
        raise CallPurposeConstructionCodegenError(
            "call-purpose construction schema changed"
        )
    expected = (BUILTIN_CLASS, ISINSTANCE, LIST_APPEND)
    if tuple(item.target for item in report.installations) != expected:
        raise CallPurposeConstructionCodegenError(
            "call-purpose installation targets changed"
        )
    if tuple(item.target for item in report.execution) != expected:
        raise CallPurposeConstructionCodegenError(
            "call-purpose execution targets changed"
        )
    if not generic_call_evidence_is_supported(report.generic_call):
        raise CallPurposeConstructionCodegenError(
            "generic CALL evidence changed"
        )
    execution = {item.target: item for item in report.execution}
    if not (
        execution[BUILTIN_CLASS].has_periodic_check
        and not execution[ISINSTANCE].has_periodic_check
        and not execution[LIST_APPEND].has_periodic_check
        and execution[LIST_APPEND].observes_heap
    ):
        raise CallPurposeConstructionCodegenError(
            "call-purpose observation boundary changed"
        )
    failure_scope = (
        "outside_initial_signal_quiescent_profile"
        if report.generic_call.periodic_suppression_condition is None
        else (
            "outside_initial_signal_quiescent_profile_when_"
            "previous_opcode_is_not_load_special"
        )
    )
    expected_failure_regions = (
        (
            ISINSTANCE,
            failure_scope,
            "guarded_refinement_without_periodic_quiescence",
            "purpose_periodic_exception = None",
            "successful call followed by a periodic exception",
            "successful return without a final periodic check",
            "CPythonCallPurpose.isinstance_without_periodic_quiescence_is_refuted",
        ),
        (
            LIST_APPEND,
            failure_scope,
            "guarded_refinement_without_periodic_quiescence",
            "purpose_periodic_exception = None",
            "heap mutation followed by a periodic exception",
            "heap mutation and successful return without a final periodic check",
            "CPythonCallPurpose.list_append_without_periodic_quiescence_is_refuted",
        ),
    )
    failure_regions = tuple(
        (
            item.target,
            item.scope,
            item.failed_claim,
            item.missing_premise,
            item.generic_observation,
            item.specialized_observation,
            item.counterexample_theorem,
        )
        for item in report.verification_failure_regions
    )
    if failure_regions != expected_failure_regions:
        raise CallPurposeConstructionCodegenError(
            "verification-failure regions changed"
        )

    install_lines = [item.source_line for item in report.installations]
    execution_lines = [item.source_line for item in report.execution]
    failure_region_targets = [
        item.target for item in report.verification_failure_regions
    ]
    failure_region_witnesses = [
        item.counterexample_theorem
        for item in report.verification_failure_regions
    ]
    return f'''(** Generated from CPython's fixed-purpose CALL installers,
    generic CALL macro, and three specialized macros in
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPurpose.

Import ListNotations.
Open Scope string_scope.

Module CallPurposeConstructionExtracted.
  Import CPythonCallPurpose.

  Definition source_version : string :=
    {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition specialization_source_file : string :=
    {_rocq_string(report.specialization_source_file)}.
  Definition target_names : list string :=
    {_string_list(list(expected))}.
  Definition installation_lines : list nat := {_nat_list(install_lines)}.
  Definition execution_lines : list nat := {_nat_list(execution_lines)}.
  Definition generic_call_line : nat := {report.generic_call.source_line}.
  Definition generic_call_protocol : string :=
    {_rocq_string(report.generic_call.protocol)}.
  Definition generic_periodic_helper : string :=
    {_rocq_string(report.generic_call.periodic_helper)}.
  Definition generic_periodic_definition_source_file : string :=
    {_rocq_string(report.generic_call.periodic_definition_source_file)}.
  Definition generic_periodic_definition_line : nat :=
    {report.generic_call.periodic_definition_line}.
  Definition generic_periodic_suppression_condition : string :=
    {_rocq_string(report.generic_call.periodic_suppression_condition or "")}.
  Definition verification_failure_region_targets : list string :=
    {_string_list(failure_region_targets)}.
  Definition verification_failure_region_witnesses : list string :=
    {_string_list(failure_region_witnesses)}.

  Inductive SuccessfulSourcePath : PurposeKind -> Prop :=
  | source_builtin_class : SuccessfulSourcePath CallBuiltinClass
  | source_isinstance : SuccessfulSourcePath CallIsInstance
  | source_list_append : SuccessfulSourcePath CallListAppend.

  Record InstalledInput (kind : PurposeKind) : Type := {{
    installed_state : PurposeState;
    installed_source_path : SuccessfulSourcePath kind;
    installed_source_precondition :
      source_precondition kind installed_state;
    installed_hybrid_contract : purpose_contract kind installed_state;
  }}.

  Theorem source_precondition_sound :
    forall kind (input : InstalledInput kind),
      source_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_source_precondition kind input). Qed.

  Theorem source_contract_explicit :
    forall kind (input : InstalledInput kind),
      purpose_contract kind (installed_state kind input).
  Proof. intros kind input. exact (installed_hybrid_contract kind input). Qed.

  Theorem source_isinstance_periodic_failure_region :
    source_precondition CallIsInstance periodic_counterexample /\\
    guard_purpose CallIsInstance periodic_counterexample = true /\\
    ~ contextual_refinement
        (specialized_purpose_call CallIsInstance periodic_counterexample)
        (generic_purpose_call CallIsInstance periodic_counterexample).
  Proof.
    exact isinstance_without_periodic_quiescence_is_refuted.
  Qed.

  Theorem source_list_append_periodic_failure_region :
    source_precondition
      CallListAppend list_append_periodic_counterexample /\\
    guard_purpose
      CallListAppend list_append_periodic_counterexample = true /\\
    ~ contextual_refinement
        (specialized_purpose_call
          CallListAppend list_append_periodic_counterexample)
        (generic_purpose_call
          CallListAppend list_append_periodic_counterexample).
  Proof.
    exact list_append_without_periodic_quiescence_is_refuted.
  Qed.

  Theorem source_purpose_refinement :
    forall kind (input : InstalledInput kind),
      guard_purpose kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_purpose_call kind (installed_state kind input))
        (generic_purpose_call kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply purpose_refinement.
    - apply source_precondition_sound.
    - apply source_contract_explicit.
    - exact Hguard.
  Qed.
End CallPurposeConstructionExtracted.

Print Assumptions
  CallPurposeConstructionExtracted.source_precondition_sound.
Print Assumptions
  CallPurposeConstructionExtracted.source_contract_explicit.
Print Assumptions
  CallPurposeConstructionExtracted.source_isinstance_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted.source_list_append_periodic_failure_region.
Print Assumptions
  CallPurposeConstructionExtracted.source_purpose_refinement.
'''
