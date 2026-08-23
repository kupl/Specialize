From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_6638a121935382fc329c.
  Import CPythonCallKw.

  Definition mutation_identity : string := "6638a121935382fc329c03f9aedf959b5dbd35fbf33da6588f439771c021138d".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_6638a121935382fc329c.

Print Assumptions GuardMutation_6638a121935382fc329c.safe_relaxation.
