From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_244f4fe3d2080d4dad39.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "244f4fe3d2080d4dad398f688c960da1a6f2491dedef0d1ebc46537156e03cee".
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
End GuardMutation_244f4fe3d2080d4dad39.

Print Assumptions GuardMutation_244f4fe3d2080d4dad39.safe_relaxation.
Print Assumptions
  GuardMutation_244f4fe3d2080d4dad39.relaxation_strictly_extends_original_guard.
