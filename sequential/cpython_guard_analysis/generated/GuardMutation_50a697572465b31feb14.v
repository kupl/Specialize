From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_50a697572465b31feb14.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "50a697572465b31feb141b5f7d1f0db1ada6aeea045b986e27c1938cea456265".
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
End GuardMutation_50a697572465b31feb14.

Print Assumptions GuardMutation_50a697572465b31feb14.safe_relaxation.
Print Assumptions
  GuardMutation_50a697572465b31feb14.relaxation_strictly_extends_original_guard.
