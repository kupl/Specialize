(** Generated from CPython's CALL_FUNCTION_EX installer, cache
    layout, generic inlined-frame entry, tuple conversion, and specialized
    macro expansion in CPython 3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38).
    Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_call Require Import CallEx.

Import ListNotations.
Open Scope string_scope.

Module CallExConstructionExtracted__artifact_dfa531e7ca3e31b2d5c2.
  Import CPythonCallEx.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition ceval_macro_source_file : string :=
    "Python/ceval_macros.h".
  Definition cache_layout_source : string :=
    "Include/internal/pycore_code.h".
  Definition cache_field_names : list string :=
    ["counter"].
  Definition cache_field_sizes : list nat :=
    [1].
  Definition cache_size : nat := 1.
  Definition installer_line : nat := 2795.
  Definition py_install_line : nat := 2807.
  Definition non_py_install_line : nat := 2810.
  Definition make_tuple_line : nat := 5658.
  Definition generic_call_line : nat := 5675.
  Definition start_frame_line : nat := 6613.
  Definition push_frame_line : nat := 4669.
  Definition enter_recursive_line : nat := 406.
  Definition py_macro_parts : list string :=
    ["_RECORD_4OS"; "unused/1"; "_CHECK_PEP_523"; "_MAKE_CALLARGS_A_TUPLE"; "_CHECK_IS_PY_CALLABLE_EX"; "_PY_FRAME_EX"; "_SAVE_RETURN_OFFSET"; "_PUSH_FRAME"].
  Definition non_py_macro_parts : list string :=
    ["unused/1"; "_CHECK_IS_NOT_PY_CALLABLE_EX"; "_MAKE_CALLARGS_A_TUPLE"; "_CALL_FUNCTION_EX_NON_PY_GENERAL"; "_CHECK_PERIODIC_AT_END"].
  Definition remaining_trusted_contracts : list string :=
    ["successful PySequence_Tuple conversion preserves the logical positional argument sequence; its allocation behavior is excluded"; "the bytecode verifier supplies NULL in the reserved slot and NULL or an exact dict for kwargs"; "_PyEvalFramePushAndInit_Ex and eventual generic Python execution have the same completion in the positive-recursion safe region"; "direct PyObject_Call and the generic non-instrumented external-call branch have the same completion"; "reference ownership, allocation failure, free-threaded mode, tracing/profiling, Tier 2/JIT, signals, and C stack exhaustion remain outside the current profile"].

  Record PyInstalledInput : Type := {
    py_installed_state : ExState;
    py_installed_source_precondition :
      ex_source_precondition py_installed_state;
    py_installed_frame_contract : ex_frame_contract py_installed_state;
  }.

  Record NonPyInstalledInput : Type := {
    non_py_installed_state : ExState;
    non_py_installed_source_precondition :
      ex_source_precondition non_py_installed_state;
    non_py_installed_external_contract :
      ex_external_call_contract non_py_installed_state;
  }.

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

  (** This theorem names a verification-failure region.  It does not classify
      the CPython implementation as a bug.  The generator emits it only after
      checking that generic dispatch reaches [_Py_EnterRecursivePy], the
      specialized macro reaches unchecked [_PUSH_FRAME], and the extracted
      [CALL_EX_PY] guard omits [_CHECK_RECURSION_REMAINING]. *)
  Theorem source_call_ex_py_refinement_failure_region :
    ex_source_precondition ex_recursion_counterexample /\
    ex_frame_contract ex_recursion_counterexample /\
    guard_call_ex_py ex_recursion_counterexample = true /\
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
End CallExConstructionExtracted__artifact_dfa531e7ca3e31b2d5c2.

Print Assumptions
  CallExConstructionExtracted__artifact_dfa531e7ca3e31b2d5c2.source_call_ex_py_refinement_in_safe_region.
Print Assumptions
  CallExConstructionExtracted__artifact_dfa531e7ca3e31b2d5c2.source_call_ex_non_py_refinement.
Print Assumptions
  CallExConstructionExtracted__artifact_dfa531e7ca3e31b2d5c2.source_call_ex_py_refinement_failure_region.
