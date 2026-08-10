From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_2248addd5873fd99881a.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "2248addd5873fd99881a50cf086561f4f8ce56a2140a0ef9170567caf771c1b5".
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
End GuardMutation_2248addd5873fd99881a.

Print Assumptions GuardMutation_2248addd5873fd99881a.safe_relaxation.
Print Assumptions
  GuardMutation_2248addd5873fd99881a.relaxation_strictly_extends_original_guard.
