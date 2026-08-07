from __future__ import annotations

from .call_kw_construction import (
    CALL_KW_CONSTRUCTION_SCHEMA_VERSION,
    CallKwConstructionReport,
)


class CallKwConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_call_kw_construction_rocq(
    report: CallKwConstructionReport,
) -> str:
    if report.schema_version != CALL_KW_CONSTRUCTION_SCHEMA_VERSION:
        raise CallKwConstructionCodegenError("CALL_KW construction schema changed")
    execution = {item.target: item for item in report.execution}
    results = {item.target: item for item in report.verification_results}
    targets = report.targets
    py_target = targets.python
    bound_target = targets.bound_method
    non_py_target = targets.non_python
    if set(execution) != {py_target, bound_target, non_py_target}:
        raise CallKwConstructionCodegenError("CALL_KW execution targets changed")
    if (
        execution[py_target].variant_id != "keyword-python"
        or execution[bound_target].variant_id != "keyword-bound-method"
        or execution[non_py_target].variant_id != "keyword-non-python"
        or not execution[py_target].has_recursion_guard
        or execution[bound_target].has_recursion_guard
        or results[py_target].status != "proved"
        or results[bound_target].status != "refuted"
        or results[non_py_target].status != "proved"
    ):
        raise CallKwConstructionCodegenError("CALL_KW verification classification changed")
    generic = report.generic_recursion
    if not all(
        (
            generic.generic_uses_inline_frame_entry,
            generic.generic_entry_checks_recursion,
            generic.specialized_push_decrements_without_check,
        )
    ):
        raise CallKwConstructionCodegenError("CALL_KW recursion evidence changed")

    paths = {path.target: path for path in report.installer.paths}
    return f'''(** Generated from CPython's CALL_KW installer, cache layout,
    version invalidation, generic entry path, and specialized macro expansion
    in CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallKw.

Import ListNotations.
Open Scope string_scope.

Module CallKwConstructionExtracted.
  Import CPythonCallKw.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installer.source_file)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(generic.bytecode_source_file)}.
  Definition ceval_macro_source_file : string :=
    {_rocq_string(generic.ceval_macro_source_file)}.
  Definition cache_layout_source : string :=
    {_rocq_string(report.cache_layout_source)}.
  Definition cache_field_names : list string :=
    {_string_list([field.name for field in report.cache_layout])}.
  Definition cache_field_sizes : list nat :=
    {_nat_list([field.size for field in report.cache_layout])}.
  Definition cache_size : nat := {report.cache_size}.
  Definition python_installer_line : nat :=
    {report.installer.python_installer_line}.
  Definition dispatcher_line : nat := {report.installer.dispatcher_line}.
  Definition generic_op_line : nat := {generic.generic_op_line}.
  Definition recursion_guard_line : nat := {generic.recursion_guard_line}.
  Definition push_frame_line : nat := {generic.push_frame_line}.
  Definition enter_recursive_line : nat := {generic.enter_recursive_line}.
  Definition execution_source_lines : list nat :=
    {_nat_list([execution[target].source_line for target in (py_target, bound_target, non_py_target)])}.
  Definition py_macro_parts : list string :=
    {_string_list(list(execution[py_target].macro_parts))}.
  Definition bound_method_macro_parts : list string :=
    {_string_list(list(execution[bound_target].macro_parts))}.
  Definition non_py_macro_parts : list string :=
    {_string_list(list(execution[non_py_target].macro_parts))}.
  Definition py_install_line : nat := {paths[py_target].source_line}.
  Definition bound_method_install_line : nat :=
    {paths[bound_target].source_line}.
  Definition non_py_install_line : nat := {paths[non_py_target].source_line}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Record PyInstalledInput : Type := {{
    py_installed_state : KwState;
    py_installed_cache_sound : kw_cache_sound py_installed_state;
  }}.

  Record NonPyInstalledInput : Type := {{
    non_py_installed_state : KwState;
    non_py_installed_vectorcall_contract :
      kw_external_vectorcall_contract non_py_installed_state;
  }}.

  Theorem source_call_kw_py_refinement :
    forall input,
      guard_call_kw_py (py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_py (py_installed_state input))
        (generic_call_kw (py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_py_refinement.
    - exact (py_installed_cache_sound input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_py_deopt_preservation :
    forall input,
      guard_call_kw_py (py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (py_installed_state input)))
        (generic_call_kw (py_installed_state input)).
  Proof. intros. apply call_kw_py_deopt_preservation. assumption. Qed.

  Theorem source_call_kw_non_py_refinement :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_kw_non_py (non_py_installed_state input))
        (generic_call_kw (non_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_kw_non_py_refinement.
    - exact (non_py_installed_vectorcall_contract input).
    - exact Hguard.
  Qed.

  Theorem source_call_kw_non_py_deopt_preservation :
    forall input,
      guard_call_kw_non_py (non_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw (non_py_installed_state input)))
        (generic_call_kw (non_py_installed_state input)).
  Proof. intros. apply call_kw_non_py_deopt_preservation. assumption. Qed.

  (** The generator emits this refutation only after checking that the generic
      path reaches [_Py_EnterRecursivePy], [_PUSH_FRAME] has no check, and the
      expanded bound-method macro omits [_CHECK_RECURSION_REMAINING]. *)
  Theorem source_call_kw_bound_method_refinement_refuted :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true /\\
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof.
    split.
    - exact bound_method_extracted_guard_allows_recursion_counterexample.
    - exact
        call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
  Qed.
End CallKwConstructionExtracted.

Print Assumptions
  CallKwConstructionExtracted.source_call_kw_py_refinement.
Print Assumptions
  CallKwConstructionExtracted.source_call_kw_non_py_refinement.
Print Assumptions
  CallKwConstructionExtracted.source_call_kw_bound_method_refinement_refuted.
'''
