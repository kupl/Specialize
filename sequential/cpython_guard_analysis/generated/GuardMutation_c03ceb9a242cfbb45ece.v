From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_c03ceb9a242cfbb45ece.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "c03ceb9a242cfbb45ece204b643666ea80ca212105316e021d748461fc7022ae".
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
End GuardMutation_c03ceb9a242cfbb45ece.

Print Assumptions GuardMutation_c03ceb9a242cfbb45ece.safe_relaxation.
Print Assumptions
  GuardMutation_c03ceb9a242cfbb45ece.relaxation_strictly_extends_original_guard.
