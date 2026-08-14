From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_08c824f838d676b04532.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "08c824f838d676b045327cd7c88594047afb34afac16292571b261e86047e220".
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
End GuardMutation_08c824f838d676b04532.

Print Assumptions GuardMutation_08c824f838d676b04532.safe_relaxation.
Print Assumptions
  GuardMutation_08c824f838d676b04532.relaxation_strictly_extends_original_guard.
