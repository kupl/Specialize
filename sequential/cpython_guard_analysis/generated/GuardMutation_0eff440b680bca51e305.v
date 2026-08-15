From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_0eff440b680bca51e305.
  Import CPythonForIter.

  Definition mutation_identity : string := "0eff440b680bca51e30547a9c3b8b58c40f9bf8cb0b5d97ff2bec3eb32cae515".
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
End GuardMutation_0eff440b680bca51e305.

Print Assumptions GuardMutation_0eff440b680bca51e305.safe_relaxation.
