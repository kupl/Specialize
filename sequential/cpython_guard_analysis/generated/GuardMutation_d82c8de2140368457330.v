From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_d82c8de2140368457330.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "d82c8de21403684573303edec9f73f348f4efbae71716805b55722c97c55c6d0".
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
End GuardMutation_d82c8de2140368457330.

Print Assumptions GuardMutation_d82c8de2140368457330.safe_relaxation.
Print Assumptions
  GuardMutation_d82c8de2140368457330.relaxation_strictly_extends_original_guard.
