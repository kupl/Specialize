From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_1b1b95f4353128ad3cba.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "1b1b95f4353128ad3cba8857787a17b264a7b26fed3298161c31c60c3c6bb21a".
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
End GuardMutation_1b1b95f4353128ad3cba.

Print Assumptions GuardMutation_1b1b95f4353128ad3cba.safe_relaxation.
Print Assumptions
  GuardMutation_1b1b95f4353128ad3cba.relaxation_strictly_extends_original_guard.
