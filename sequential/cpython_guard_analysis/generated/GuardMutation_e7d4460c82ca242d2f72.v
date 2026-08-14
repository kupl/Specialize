From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_e7d4460c82ca242d2f72.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "e7d4460c82ca242d2f72407e78bb08800fae8c7eb55b017b14388c71ac0595bf".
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
End GuardMutation_e7d4460c82ca242d2f72.

Print Assumptions GuardMutation_e7d4460c82ca242d2f72.safe_relaxation.
Print Assumptions
  GuardMutation_e7d4460c82ca242d2f72.relaxation_strictly_extends_original_guard.
