From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_b25749d0e7ab87c338e3.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "b25749d0e7ab87c338e3a4963b91f2d643028137c26cd870dbc5a102c1e1680f".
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
End GuardMutation_b25749d0e7ab87c338e3.

Print Assumptions GuardMutation_b25749d0e7ab87c338e3.safe_relaxation.
Print Assumptions
  GuardMutation_b25749d0e7ab87c338e3.relaxation_strictly_extends_original_guard.
