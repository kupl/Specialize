From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_ad037bf82692e59ab19a.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "ad037bf82692e59ab19acc783244d977561b7cee01f082087d7c4a4c0966da0e".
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
End GuardMutation_ad037bf82692e59ab19a.

Print Assumptions GuardMutation_ad037bf82692e59ab19a.safe_relaxation.
Print Assumptions
  GuardMutation_ad037bf82692e59ab19a.relaxation_strictly_extends_original_guard.
