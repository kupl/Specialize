From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_1269b4235dee267ae698.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "1269b4235dee267ae6986c5cde056f1f3333c1ae074e65d9ce440652ad529a0f".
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
End GuardMutation_1269b4235dee267ae698.

Print Assumptions GuardMutation_1269b4235dee267ae698.safe_relaxation.
Print Assumptions
  GuardMutation_1269b4235dee267ae698.relaxation_strictly_extends_original_guard.
