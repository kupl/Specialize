From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_024c65afd2421d0aadc3.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "024c65afd2421d0aadc3a627cf9b582d41c0e67e504c8a81733031988baf645d".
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
End GuardMutation_024c65afd2421d0aadc3.

Print Assumptions GuardMutation_024c65afd2421d0aadc3.safe_relaxation.
Print Assumptions
  GuardMutation_024c65afd2421d0aadc3.relaxation_strictly_extends_original_guard.
