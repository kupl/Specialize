From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_0b3a06053ec005f814cc.
  Import CPythonCallKw.

  Definition mutation_identity : string := "0b3a06053ec005f814cc42636a68fee8219040072a34a65b6ba1af4c32bcfe57".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_0b3a06053ec005f814cc.

Print Assumptions GuardMutation_0b3a06053ec005f814cc.safe_relaxation.
