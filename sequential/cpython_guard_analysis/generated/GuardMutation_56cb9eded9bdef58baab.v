From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_56cb9eded9bdef58baab.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "56cb9eded9bdef58baab8032a0591e5689dd307364149705359e8eb8085573d1".
  Definition required_frame_transfers : nat := 1.

  Theorem safe_relaxation :
    forall remaining,
      relaxed_guard remaining = true ->
      contextual_refinement
        (specialized_transfer required_frame_transfers remaining)
        (generic_transfer required_frame_transfers remaining).
  Proof. exact one_frame_relaxed_refinement. Qed.

  Theorem relaxation_strictly_extends_original_guard :
    relaxed_guard 1 = true /\ original_guard 1 = false.
  Proof. exact CPythonCallRecursionThreshold.relaxation_strictly_extends_original_guard. Qed.
End GuardMutation_56cb9eded9bdef58baab.

Print Assumptions GuardMutation_56cb9eded9bdef58baab.safe_relaxation.
Print Assumptions
  GuardMutation_56cb9eded9bdef58baab.relaxation_strictly_extends_original_guard.
