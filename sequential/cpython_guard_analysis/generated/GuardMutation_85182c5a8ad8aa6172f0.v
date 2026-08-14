From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_85182c5a8ad8aa6172f0.
  Import CPythonCallKw.

  Definition mutation_identity : string := "85182c5a8ad8aa6172f07fec5e159fc3495369e0899ad1232a2da0e89b112d2c".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_85182c5a8ad8aa6172f0.

Print Assumptions GuardMutation_85182c5a8ad8aa6172f0.safe_relaxation.
