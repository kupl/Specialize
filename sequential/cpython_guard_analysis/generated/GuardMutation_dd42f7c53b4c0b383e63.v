From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_dd42f7c53b4c0b383e63.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "dd42f7c53b4c0b383e639c3f75511b816353f67270dae01951560932610e64c9".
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
End GuardMutation_dd42f7c53b4c0b383e63.

Print Assumptions GuardMutation_dd42f7c53b4c0b383e63.safe_relaxation.
Print Assumptions
  GuardMutation_dd42f7c53b4c0b383e63.relaxation_strictly_extends_original_guard.
