From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_1fc54cb0bb8bc4d81c72.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "1fc54cb0bb8bc4d81c72beb7dfb078bfa81bea78c5d9ae31d2dd1c00fff2a76d".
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
End GuardMutation_1fc54cb0bb8bc4d81c72.

Print Assumptions GuardMutation_1fc54cb0bb8bc4d81c72.safe_relaxation.
Print Assumptions
  GuardMutation_1fc54cb0bb8bc4d81c72.relaxation_strictly_extends_original_guard.
