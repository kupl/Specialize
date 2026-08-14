From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_f8c89dee4ff358db01bd.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "f8c89dee4ff358db01bdb46a3b842beaf8c9ea9df95f0075fd4fd43743d43e43".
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
End GuardMutation_f8c89dee4ff358db01bd.

Print Assumptions GuardMutation_f8c89dee4ff358db01bd.safe_relaxation.
Print Assumptions
  GuardMutation_f8c89dee4ff358db01bd.relaxation_strictly_extends_original_guard.
