From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_9b4ac58201b6c88133c3.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "9b4ac58201b6c88133c36927b13aeb529be3117b05dbd663f6178cfc6554ccf2".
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
End GuardMutation_9b4ac58201b6c88133c3.

Print Assumptions GuardMutation_9b4ac58201b6c88133c3.safe_relaxation.
Print Assumptions
  GuardMutation_9b4ac58201b6c88133c3.relaxation_strictly_extends_original_guard.
