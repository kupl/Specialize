From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_44eb11f866faac9b7252.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "44eb11f866faac9b7252937dd8198bd02c3630fffa036e057656654ae766f3ad".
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
End GuardMutation_44eb11f866faac9b7252.

Print Assumptions GuardMutation_44eb11f866faac9b7252.safe_relaxation.
Print Assumptions
  GuardMutation_44eb11f866faac9b7252.relaxation_strictly_extends_original_guard.
