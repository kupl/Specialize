From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_b0d3bedff2fd556a0dae.
  Import CPythonForIter.

  Definition mutation_identity : string := "b0d3bedff2fd556a0dae88cad3a8163ea853254099faab0485488d5d186075d9".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_for_iter IterList.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_for_iter IterList.

  Theorem safe_relaxation : forall s,
    installation_precondition IterList s ->
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_for_iter s).
  Proof. exact (for_iter_refinement IterList). Qed.
End GuardMutation_b0d3bedff2fd556a0dae.

Print Assumptions GuardMutation_b0d3bedff2fd556a0dae.safe_relaxation.
