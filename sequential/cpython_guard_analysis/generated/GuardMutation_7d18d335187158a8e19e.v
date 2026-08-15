From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_7d18d335187158a8e19e.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "7d18d335187158a8e19ef4c5677cdcdc49f624441862622b30f3c6ccab715c6f".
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
End GuardMutation_7d18d335187158a8e19e.

Print Assumptions GuardMutation_7d18d335187158a8e19e.safe_relaxation.
Print Assumptions
  GuardMutation_7d18d335187158a8e19e.relaxation_strictly_extends_original_guard.
