From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_af81a8a6542f3429c0f1.
  Import CPythonForIter.

  Definition mutation_identity : string := "af81a8a6542f3429c0f1213be2c4f4da363bf5cccae6bcdb262195423a1ba0bb".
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
End GuardMutation_af81a8a6542f3429c0f1.

Print Assumptions GuardMutation_af81a8a6542f3429c0f1.safe_relaxation.
