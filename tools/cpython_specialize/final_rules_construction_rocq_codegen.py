from __future__ import annotations
from typing import Protocol

from .final_rules_construction import FinalRulesReport


def _s(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


class _CallAllocInitReport(Protocol):
    cpython_version: str
    commit: str


def generate_call_alloc_init_rocq(report: _CallAllocInitReport) -> str:
    consuming = getattr(report, "protocol", "") == "consuming-inline-guards"
    guard = "guard_alloc_init_consuming" if consuming else "guard_alloc_init"
    precondition = (
        "fast_path_precondition_consuming"
        if consuming else "fast_path_precondition"
    )
    specialized = (
        "specialized_call_consuming" if consuming else "specialized_call"
    )
    guard_theorem = (
        "guard_sufficient_consuming" if consuming else "guard_sufficient"
    )
    refinement_theorem = (
        "refinement_consuming" if consuming else "refinement"
    )
    deopt_theorem = (
        "deopt_preservation_consuming" if consuming else "deopt_preservation"
    )
    return f'''(** Generated source certificate for CPython {report.cpython_version}
    ({report.commit}); do not edit. *)
From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.
Module CallAllocInitConstructionExtracted.
  Import CPythonCallAllocInit.
  Definition source_commit : string := {_s(report.commit)}.
  Definition cleanup_contract_name : string :=
    "cached init plus EXIT_INIT_CHECK refines generic type_call".
  Record InstalledInput := {{
    installed_state : State;
    installed_init_cache_contract : init_cache_contract installed_state;
  }}.
  Theorem source_guard_sufficient : forall input,
    {guard} (installed_state input) = true ->
    {precondition} (installed_state input).
  Proof. intros; apply {guard_theorem}; assumption. Qed.
  Theorem source_refinement : forall input,
    {guard} (installed_state input) = true ->
    contextual_refinement ({specialized} (installed_state input))
      (generic_call (installed_state input)).
  Proof. intros input Hg. apply {refinement_theorem}; [apply installed_init_cache_contract|exact Hg]. Qed.
  Theorem source_deopt_preservation : forall input,
    {guard} (installed_state input) = false ->
    contextual_refinement (generic_call (deopt (installed_state input)))
      (generic_call (installed_state input)).
  Proof. intros input Hguard. apply {deopt_theorem}. exact Hguard. Qed.
End CallAllocInitConstructionExtracted.
Print Assumptions CallAllocInitConstructionExtracted.source_refinement.
'''


def generate_final_rules_rocq(report: FinalRulesReport) -> tuple[str, str]:
    binary = f'''(** Portable relation-valued construction certificate for
    CPython {report.cpython_version} ({report.commit}); do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
Module BinaryOpExtendConstructionExtracted.
  Import CPythonBinaryOpExtend.
  Definition source_commit : string := {_s(report.commit)}.
  Definition descriptor_count : nat := {report.descriptor_count}.
  Record InstalledInput := {{
    installed_state : State;
    installed_stack_shape : exists rhs lhs rest,
      stack installed_state = rhs :: lhs :: rest;
    installed_descriptor_row : nat;
    installed_descriptor_row_bound :
      installed_descriptor_row < descriptor_count;
    installed_fast_completions : completion_relation;
    installed_generic_completions : completion_relation;
  }}.
  Record CertifiedInstalledInput := {{
    certified_installed_input : InstalledInput;
    certified_relation_evidence : action_relational_contract
      (installed_fast_completions certified_installed_input)
      (installed_generic_completions certified_installed_input);
  }}.
  Theorem source_guard_sufficient : forall input,
    guard_extend (installed_state input) = true ->
    fast_path_precondition (installed_state input).
  Proof. intros input Hg. apply guard_sufficient; [exact Hg|apply installed_stack_shape]. Qed.
  Theorem source_refinement : forall input,
    action_relational_contract
      (installed_fast_completions input)
      (installed_generic_completions input) ->
    guard_extend (installed_state input) = true ->
    contextual_relational_refinement
      (specialized_extend_relation (installed_state input)
        (installed_fast_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof. intros input Hagreement Hg. apply relational_refinement; assumption. Qed.
  Theorem source_deopt_preservation : forall input,
    guard_extend (installed_state input) = false ->
    contextual_relational_refinement
      (generic_binary_op_relation (deopt_relation (installed_state input))
        (installed_generic_completions input))
      (generic_binary_op_relation (installed_state input)
        (installed_generic_completions input)).
  Proof. intros input Hguard. apply relational_deopt_preservation. exact Hguard. Qed.
End BinaryOpExtendConstructionExtracted.
Print Assumptions BinaryOpExtendConstructionExtracted.source_refinement.
'''
    return binary, generate_call_alloc_init_rocq(report)
