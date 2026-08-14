From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_335b6ee9c9f7d43241d5.
  Import CPythonCallKw.

  Definition mutation_identity : string := "335b6ee9c9f7d43241d585d43e7d4bb07847432aaa702997a91710e0c341c329".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_335b6ee9c9f7d43241d5.

Print Assumptions GuardMutation_335b6ee9c9f7d43241d5.safe_relaxation.
