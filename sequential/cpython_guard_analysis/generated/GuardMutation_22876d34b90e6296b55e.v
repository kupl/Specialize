From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_22876d34b90e6296b55e.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "22876d34b90e6296b55ecffd430e3df86b6e24ac8787d55d66ca36aa75010b2c".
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
End GuardMutation_22876d34b90e6296b55e.

Print Assumptions GuardMutation_22876d34b90e6296b55e.safe_relaxation.
Print Assumptions
  GuardMutation_22876d34b90e6296b55e.relaxation_strictly_extends_original_guard.
