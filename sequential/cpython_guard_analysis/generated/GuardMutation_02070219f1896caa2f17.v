From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_02070219f1896caa2f17.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "02070219f1896caa2f17e2f0660b32526ba70adbd49336404affbbfabe2f8662".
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
End GuardMutation_02070219f1896caa2f17.

Print Assumptions GuardMutation_02070219f1896caa2f17.safe_relaxation.
Print Assumptions
  GuardMutation_02070219f1896caa2f17.relaxation_strictly_extends_original_guard.
