From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_55b006c3a6f6bfa1da35.
  Import CPythonCallKw.

  Definition mutation_identity : string := "55b006c3a6f6bfa1da35ec8591506db8e36ae25e66f14efb51a8eedf3ab67f10".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_55b006c3a6f6bfa1da35.

Print Assumptions GuardMutation_55b006c3a6f6bfa1da35.safe_relaxation.
