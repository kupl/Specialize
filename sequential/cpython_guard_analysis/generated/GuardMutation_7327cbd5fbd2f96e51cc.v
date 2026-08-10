From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_7327cbd5fbd2f96e51cc.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "7327cbd5fbd2f96e51ccd4d28b20f8e4fc455334dd2b20851aca208620b33aea".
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
End GuardMutation_7327cbd5fbd2f96e51cc.

Print Assumptions GuardMutation_7327cbd5fbd2f96e51cc.safe_relaxation.
Print Assumptions
  GuardMutation_7327cbd5fbd2f96e51cc.relaxation_strictly_extends_original_guard.
