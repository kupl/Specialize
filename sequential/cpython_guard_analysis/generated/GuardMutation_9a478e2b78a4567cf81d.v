From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_9a478e2b78a4567cf81d.
  Import CPythonForIter.

  Definition mutation_identity : string := "9a478e2b78a4567cf81d65d52484414ab25a4f2f97ac977ff9287eda921e7a1a".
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
End GuardMutation_9a478e2b78a4567cf81d.

Print Assumptions GuardMutation_9a478e2b78a4567cf81d.safe_relaxation.
