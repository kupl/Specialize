From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_1b61db8bde6cb593b2e7.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "1b61db8bde6cb593b2e7ed70285638752f1dc4085d67c1c14cbc9c27f21a63ed".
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
End GuardMutation_1b61db8bde6cb593b2e7.

Print Assumptions GuardMutation_1b61db8bde6cb593b2e7.safe_relaxation.
Print Assumptions
  GuardMutation_1b61db8bde6cb593b2e7.relaxation_strictly_extends_original_guard.
