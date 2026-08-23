From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_41a264cf2d8c4e628b8b.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "41a264cf2d8c4e628b8b96a1e7e56c45580633d96464fd9e9772f542290b3e27".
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
End GuardMutation_41a264cf2d8c4e628b8b.

Print Assumptions GuardMutation_41a264cf2d8c4e628b8b.safe_relaxation.
Print Assumptions
  GuardMutation_41a264cf2d8c4e628b8b.relaxation_strictly_extends_original_guard.
