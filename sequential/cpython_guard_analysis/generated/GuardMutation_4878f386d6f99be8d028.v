From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_4878f386d6f99be8d028.
  Import CPythonCallKw.

  Definition mutation_identity : string := "4878f386d6f99be8d028d846f4123ec34368d56a378eda2d187d75f4ba67a109".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwBoundMethod input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwBoundMethod input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwBoundMethod). Qed.
End GuardMutation_4878f386d6f99be8d028.

Print Assumptions GuardMutation_4878f386d6f99be8d028.safe_relaxation.
