From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_f4465f4c4a272ec258ab.
  Import CPythonForIter.

  Definition mutation_identity : string := "f4465f4c4a272ec258ab02ffbf4ebf65f37394d50942c3dafc74f10dd42e7a37".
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
End GuardMutation_f4465f4c4a272ec258ab.

Print Assumptions GuardMutation_f4465f4c4a272ec258ab.safe_relaxation.
