From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_fc236d6703a447d33fd8.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "fc236d6703a447d33fd8f57bf25f231a49d936db2e26dcd2a75cc9dc1a35aab5".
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
End GuardMutation_fc236d6703a447d33fd8.

Print Assumptions GuardMutation_fc236d6703a447d33fd8.safe_relaxation.
Print Assumptions
  GuardMutation_fc236d6703a447d33fd8.relaxation_strictly_extends_original_guard.
