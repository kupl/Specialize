From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_629716e01aa5181563d3.
  Import CPythonCallKw.

  Definition mutation_identity : string := "629716e01aa5181563d3cc0eccf413d85e83765904a38bdd7a0323c285b1b7dd".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_629716e01aa5181563d3.

Print Assumptions GuardMutation_629716e01aa5181563d3.safe_relaxation.
