From Stdlib Require Import String.
From CRIS.cpython_for_iter Require Import ForIter.

Open Scope string_scope.

Module GuardMutation_f9bdeb8065e54839753d.
  Import CPythonForIter.

  Definition mutation_identity : string := "f9bdeb8065e54839753d785fb5765e1111217c4303010704665f008eb8084132".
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
End GuardMutation_f9bdeb8065e54839753d.

Print Assumptions GuardMutation_f9bdeb8065e54839753d.safe_relaxation.
