From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_d5950906dd164cf6033c.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "d5950906dd164cf6033c567da0051b00657f145ed749d2f3b623b00d8524000f".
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
End GuardMutation_d5950906dd164cf6033c.

Print Assumptions GuardMutation_d5950906dd164cf6033c.safe_relaxation.
Print Assumptions
  GuardMutation_d5950906dd164cf6033c.relaxation_strictly_extends_original_guard.
