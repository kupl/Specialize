From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_ef37f3534c20ee5cf493.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "ef37f3534c20ee5cf4933c5946aad69df0eacff7f9a1c1c9c17ed8efdf7c1cc3".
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
End GuardMutation_ef37f3534c20ee5cf493.

Print Assumptions GuardMutation_ef37f3534c20ee5cf493.safe_relaxation.
Print Assumptions
  GuardMutation_ef37f3534c20ee5cf493.relaxation_strictly_extends_original_guard.
