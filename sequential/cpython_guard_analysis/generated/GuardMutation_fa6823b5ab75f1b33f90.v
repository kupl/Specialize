From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_fa6823b5ab75f1b33f90.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "fa6823b5ab75f1b33f90f1497c8b7acecefaed1a36ea372ad25de1f82568d3fe".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludeBoundMethod input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludeBoundMethod input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludeBoundMethod). Qed.
End GuardMutation_fa6823b5ab75f1b33f90.

Print Assumptions GuardMutation_fa6823b5ab75f1b33f90.safe_relaxation.
