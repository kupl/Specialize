From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_e91366dd21c97b35a1fd.
  Import CPythonForIter.

  Definition mutation_identity : string := "e91366dd21c97b35a1fd126222fa73234a760ee6efb6af3aa8883f3853aec72b".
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
End GuardMutation_e91366dd21c97b35a1fd.

Print Assumptions GuardMutation_e91366dd21c97b35a1fd.safe_relaxation.
