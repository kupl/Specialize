From Stdlib Require Import String.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_77c51d06d80911fd0e4d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "77c51d06d80911fd0e4d10c7d1e126424b2e38153af629ae1a8011e2de023a48".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_subscript KListInt.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_subscript KListInt.

  Theorem safe_relaxation : forall s,
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_binary_subscr s).
  Proof. exact (subscript_refinement KListInt). Qed.
End GuardMutation_77c51d06d80911fd0e4d.

Print Assumptions GuardMutation_77c51d06d80911fd0e4d.safe_relaxation.
