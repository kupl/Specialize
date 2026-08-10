From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_e98677b0f5e6aca27f12.
  Import CPythonCallKw.

  Definition mutation_identity : string := "e98677b0f5e6aca27f1282cddab031c6aab3bf22cbea1bf9b182de09143a31ea".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_e98677b0f5e6aca27f12.

Print Assumptions GuardMutation_e98677b0f5e6aca27f12.safe_relaxation.
