From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_47b3614c72d37fbbd063.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "47b3614c72d37fbbd063ebf7b6f6107251d711aa03e86a16bf7a9e941549c459".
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
End GuardMutation_47b3614c72d37fbbd063.

Print Assumptions GuardMutation_47b3614c72d37fbbd063.safe_relaxation.
Print Assumptions
  GuardMutation_47b3614c72d37fbbd063.relaxation_strictly_extends_original_guard.
