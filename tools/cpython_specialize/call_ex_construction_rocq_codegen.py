from __future__ import annotations

from .call_ex_construction import (
    CALL_EX_CONSTRUCTION_SCHEMA_VERSION,
    CallExConstructionReport,
)


class CallExConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_call_ex_construction_rocq(
    report: CallExConstructionReport,
) -> str:
    if report.schema_version != CALL_EX_CONSTRUCTION_SCHEMA_VERSION:
        raise CallExConstructionCodegenError("CALL_EX construction schema changed")
    execution = {item.target: item for item in report.execution}
    results = {item.target: item for item in report.verification_results}
    py_target = report.targets.python
    non_py_target = report.targets.non_python
    if set(execution) != {py_target, non_py_target}:
        raise CallExConstructionCodegenError("CALL_EX execution targets changed")
    py_guarded = execution[py_target].has_recursion_guard
    if (
        execution[py_target].variant_id
        != ("extended-python-guarded" if py_guarded else "extended-python")
        or execution[non_py_target].variant_id != "extended-non-python"
        or results[py_target].status != ("proved" if py_guarded else "refuted")
        or results[non_py_target].status != "proved"
        or not execution[py_target].callargs_conversion_before_callable_guard
        or execution[non_py_target].callargs_conversion_before_callable_guard
    ):
        raise CallExConstructionCodegenError(
            "CALL_EX verification classification or guard order changed"
        )
    generic = report.generic_execution
    if not all(
        (
            generic.generic_uses_inline_frame_entry,
            generic.generic_entry_checks_recursion,
            generic.specialized_push_decrements_without_check,
            generic.tuple_conversion_argument_preservation_contract_required,
        )
    ):
        raise CallExConstructionCodegenError("CALL_EX generic evidence changed")
    failure_regions = report.verification_failure_regions
    if py_guarded and failure_regions:
        raise CallExConstructionCodegenError(
            "guarded CALL_EX_PY retains a verification-failure region"
        )
    if not py_guarded and (
        len(failure_regions) != 1
        or failure_regions[0].target != py_target
        or failure_regions[0].bug_classification
    ):
        raise CallExConstructionCodegenError(
            "CALL_EX verification-failure regions changed"
        )
    paths = {path.target: path for path in report.installer.paths}

    if py_guarded:
        py_classification_theorem = '''
  Theorem source_call_ex_py_refinement :
    forall input,
      guard_call_ex_py_guarded (py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_ex_py (py_installed_state input))
        (generic_call_ex (py_installed_state input)).
  Proof.
    intros input Hguard.
    apply call_ex_py_guarded_refinement.
    - exact (py_installed_frame_contract input).
    - exact Hguard.
  Qed.
'''
        py_classification_print = '''
Print Assumptions
  CallExConstructionExtracted.source_call_ex_py_refinement.
'''
    else:
        py_classification_theorem = '''
  (** This theorem names a verification-failure region.  It does not classify
      the CPython implementation as a bug.  The generator emits it only after
      checking that generic dispatch reaches [_Py_EnterRecursivePy], the
      specialized macro reaches unchecked [_PUSH_FRAME], and the extracted
      [CALL_EX_PY] guard omits [_CHECK_RECURSION_REMAINING]. *)
  Theorem source_call_ex_py_refinement_failure_region :
    ex_source_precondition ex_recursion_counterexample /\\
    ex_frame_contract ex_recursion_counterexample /\\
    guard_call_ex_py ex_recursion_counterexample = true /\\
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample).
  Proof.
    split; [exact ex_recursion_counterexample_source_well_formed|].
    split; [exact ex_recursion_counterexample_satisfies_frame_contract|].
    split.
    - exact ex_extracted_guard_allows_recursion_counterexample.
    - exact call_ex_py_extracted_guard_not_sufficient_for_refinement.
  Qed.
'''
        py_classification_print = '''
Print Assumptions
  CallExConstructionExtracted.source_call_ex_py_refinement_failure_region.
'''

    return (f'''(** Generated from CPython's CALL_FUNCTION_EX installer, cache
    layout, generic inlined-frame entry, tuple conversion, and specialized
    macro expansion in CPython {report.cpython_version} ({report.commit}).
    Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallEx.

Import ListNotations.
Open Scope string_scope.

Module CallExConstructionExtracted.
  Import CPythonCallEx.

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
  Definition installer_line : nat := {report.installer.function_line}.
  Definition py_install_line : nat := {paths[py_target].source_line}.
  Definition non_py_install_line : nat := {paths[non_py_target].source_line}.
  Definition make_tuple_line : nat := {generic.make_tuple_line}.
  Definition generic_call_line : nat := {generic.generic_call_line}.
  Definition start_frame_line : nat := {generic.start_frame_line}.
  Definition push_frame_line : nat := {generic.push_frame_line}.
  Definition enter_recursive_line : nat := {generic.enter_recursive_line}.
  Definition py_macro_parts : list string :=
    {_string_list(list(execution[py_target].macro_parts))}.
  Definition non_py_macro_parts : list string :=
    {_string_list(list(execution[non_py_target].macro_parts))}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Record PyInstalledInput : Type := {{
    py_installed_state : ExState;
    py_installed_source_precondition :
      ex_source_precondition py_installed_state;
    py_installed_frame_contract : ex_frame_contract py_installed_state;
  }}.

  Record NonPyInstalledInput : Type := {{
    non_py_installed_state : ExState;
    non_py_installed_source_precondition :
      ex_source_precondition non_py_installed_state;
    non_py_installed_external_contract :
      ex_external_call_contract non_py_installed_state;
  }}.

  Theorem source_call_ex_py_refinement_in_safe_region :
    forall input,
      guard_call_ex_py (py_installed_state input) = true ->
      Nat.ltb 0
        (ex_recursion_remaining (py_installed_state input)) = true ->
      contextual_refinement
        (specialized_call_ex_py (py_installed_state input))
        (generic_call_ex (py_installed_state input)).
  Proof.
    intros input Hguard Hrecursion.
    apply call_ex_py_refinement_in_safe_region.
    - exact (py_installed_frame_contract input).
    - exact Hguard.
    - exact Hrecursion.
  Qed.

  Theorem source_call_ex_non_py_refinement :
    forall input,
      guard_call_ex_non_py (non_py_installed_state input) = true ->
      contextual_refinement
        (specialized_call_ex_non_py (non_py_installed_state input))
        (generic_call_ex (non_py_installed_state input)).
  Proof.
    intros input Hguard. apply call_ex_non_py_refinement.
    - exact (non_py_installed_external_contract input).
    - exact Hguard.
  Qed.

  Theorem source_call_ex_non_py_deopt_preservation :
    forall input,
      guard_call_ex_non_py (non_py_installed_state input) = false ->
      contextual_refinement
        (generic_call_ex (deopt_ex (non_py_installed_state input)))
        (generic_call_ex (non_py_installed_state input)).
  Proof. intros. apply call_ex_non_py_deopt_preservation. assumption. Qed.

{py_classification_theorem}
End CallExConstructionExtracted.

Print Assumptions
  CallExConstructionExtracted.source_call_ex_py_refinement_in_safe_region.
Print Assumptions
  CallExConstructionExtracted.source_call_ex_non_py_refinement.
{py_classification_print}
''').rstrip() + "\n"
