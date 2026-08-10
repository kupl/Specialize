From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_cdb1bd29225eae979d1f.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "cdb1bd29225eae979d1fb29c8ee0c4dd9f28ea5be3f8f9fcdb612e284c26783d".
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
End GuardMutation_cdb1bd29225eae979d1f.

Print Assumptions GuardMutation_cdb1bd29225eae979d1f.safe_relaxation.
Print Assumptions
  GuardMutation_cdb1bd29225eae979d1f.relaxation_strictly_extends_original_guard.
