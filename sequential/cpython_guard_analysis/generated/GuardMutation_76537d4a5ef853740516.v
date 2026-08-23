From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_76537d4a5ef853740516.
  Import CPythonForIter.

  Definition mutation_identity : string := "76537d4a5ef853740516e659c0aaba7484cba686c9c450d46cd3f03baac863bb".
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
End GuardMutation_76537d4a5ef853740516.

Print Assumptions GuardMutation_76537d4a5ef853740516.safe_relaxation.
