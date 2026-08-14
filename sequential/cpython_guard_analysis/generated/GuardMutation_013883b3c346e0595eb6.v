From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_013883b3c346e0595eb6.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "013883b3c346e0595eb688af9ffba6b8be309d97577cc798d2e37cd4abf7a845".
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
End GuardMutation_013883b3c346e0595eb6.

Print Assumptions GuardMutation_013883b3c346e0595eb6.safe_relaxation.
Print Assumptions
  GuardMutation_013883b3c346e0595eb6.relaxation_strictly_extends_original_guard.
