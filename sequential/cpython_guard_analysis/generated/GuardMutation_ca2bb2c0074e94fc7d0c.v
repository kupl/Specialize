From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_ca2bb2c0074e94fc7d0c.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "ca2bb2c0074e94fc7d0cf36020d993ff139b2e3bef93476d44ae4387a9e365a8".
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
End GuardMutation_ca2bb2c0074e94fc7d0c.

Print Assumptions GuardMutation_ca2bb2c0074e94fc7d0c.safe_relaxation.
Print Assumptions
  GuardMutation_ca2bb2c0074e94fc7d0c.relaxation_strictly_extends_original_guard.
