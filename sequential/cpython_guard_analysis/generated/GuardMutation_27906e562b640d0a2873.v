From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_27906e562b640d0a2873.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "27906e562b640d0a287373d3a01ae3f7e6baf762f5391a339a7f57d440443426".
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
End GuardMutation_27906e562b640d0a2873.

Print Assumptions GuardMutation_27906e562b640d0a2873.safe_relaxation.
Print Assumptions
  GuardMutation_27906e562b640d0a2873.relaxation_strictly_extends_original_guard.
