From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_eb038f5ae985d31dba23.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "eb038f5ae985d31dba23e5cbab7e1ea06bede43931012e6b3414d5e5fcf6bbe6".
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
End GuardMutation_eb038f5ae985d31dba23.

Print Assumptions GuardMutation_eb038f5ae985d31dba23.safe_relaxation.
Print Assumptions
  GuardMutation_eb038f5ae985d31dba23.relaxation_strictly_extends_original_guard.
