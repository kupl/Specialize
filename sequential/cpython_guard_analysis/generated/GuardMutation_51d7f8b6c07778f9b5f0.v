From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_51d7f8b6c07778f9b5f0.
  Import CPythonForIter.

  Definition mutation_identity : string := "51d7f8b6c07778f9b5f091385a75b6c4a321ac1c0b231cd5021fefbda9c79517".
  Definition profile_projected_mutated_guard : State -> bool :=
    guard_for_iter IterRange.
  Definition profile_projected_mutated_specialized : State -> Outcome :=
    specialized_for_iter IterRange.

  Theorem safe_relaxation : forall s,
    installation_precondition IterRange s ->
    profile_projected_mutated_guard s = true ->
    contextual_refinement
      (profile_projected_mutated_specialized s)
      (generic_for_iter s).
  Proof. exact (for_iter_refinement IterRange). Qed.
End GuardMutation_51d7f8b6c07778f9b5f0.

Print Assumptions GuardMutation_51d7f8b6c07778f9b5f0.safe_relaxation.
