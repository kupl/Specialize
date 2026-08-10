From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_9755a2a48954d74861eb.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "9755a2a48954d74861eb14b1e0e4a9a69636d1ae429fc3f47769ec5c7534cdfe".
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
End GuardMutation_9755a2a48954d74861eb.

Print Assumptions GuardMutation_9755a2a48954d74861eb.safe_relaxation.
Print Assumptions
  GuardMutation_9755a2a48954d74861eb.relaxation_strictly_extends_original_guard.
