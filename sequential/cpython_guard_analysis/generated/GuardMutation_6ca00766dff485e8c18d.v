From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_6ca00766dff485e8c18d.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "6ca00766dff485e8c18d96c7235e931f5c52eb1c0133cd98ee615abdf24d2197".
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
End GuardMutation_6ca00766dff485e8c18d.

Print Assumptions GuardMutation_6ca00766dff485e8c18d.safe_relaxation.
Print Assumptions
  GuardMutation_6ca00766dff485e8c18d.relaxation_strictly_extends_original_guard.
