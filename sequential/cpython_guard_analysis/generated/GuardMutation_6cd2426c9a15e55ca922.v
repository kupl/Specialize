From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_6cd2426c9a15e55ca922.
  Import CPythonCallKw.

  Definition mutation_identity : string := "6cd2426c9a15e55ca92202758f11386b7d85bd677c216248a8eeadebc9e42f39".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_6cd2426c9a15e55ca922.

Print Assumptions GuardMutation_6cd2426c9a15e55ca922.safe_relaxation.
