From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_4a7cefe54a686120a1a7.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "4a7cefe54a686120a1a7f954af0907b3ebf049be055bafc0444940ff73ea6d13".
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
End GuardMutation_4a7cefe54a686120a1a7.

Print Assumptions GuardMutation_4a7cefe54a686120a1a7.safe_relaxation.
Print Assumptions
  GuardMutation_4a7cefe54a686120a1a7.relaxation_strictly_extends_original_guard.
