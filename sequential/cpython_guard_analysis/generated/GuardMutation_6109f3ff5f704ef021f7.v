From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_6109f3ff5f704ef021f7.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "6109f3ff5f704ef021f799fc8607be2df458a28e4884183cfec8fecb47e3045f".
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
End GuardMutation_6109f3ff5f704ef021f7.

Print Assumptions GuardMutation_6109f3ff5f704ef021f7.safe_relaxation.
Print Assumptions
  GuardMutation_6109f3ff5f704ef021f7.relaxation_strictly_extends_original_guard.
