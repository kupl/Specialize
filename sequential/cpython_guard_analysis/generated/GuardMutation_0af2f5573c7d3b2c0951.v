From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_0af2f5573c7d3b2c0951.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "0af2f5573c7d3b2c09513b91444ffdc3a0d4edd9bd2c2fd653ed19ee709b14c3".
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
End GuardMutation_0af2f5573c7d3b2c0951.

Print Assumptions GuardMutation_0af2f5573c7d3b2c0951.safe_relaxation.
Print Assumptions
  GuardMutation_0af2f5573c7d3b2c0951.relaxation_strictly_extends_original_guard.
