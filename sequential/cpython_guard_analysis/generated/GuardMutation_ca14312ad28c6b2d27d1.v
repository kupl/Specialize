From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_ca14312ad28c6b2d27d1.
  Import CPythonForIter.

  Definition mutation_identity : string := "ca14312ad28c6b2d27d162e479058ed1f15b6082963c8ae93f4238c130bf9a9d".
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
End GuardMutation_ca14312ad28c6b2d27d1.

Print Assumptions GuardMutation_ca14312ad28c6b2d27d1.safe_relaxation.
