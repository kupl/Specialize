From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_bfc20e1b963763e32fa5.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "bfc20e1b963763e32fa526cf7151ef0456a2998bfcdd311c7ec4e797574164a6".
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
End GuardMutation_bfc20e1b963763e32fa5.

Print Assumptions GuardMutation_bfc20e1b963763e32fa5.safe_relaxation.
Print Assumptions
  GuardMutation_bfc20e1b963763e32fa5.relaxation_strictly_extends_original_guard.
