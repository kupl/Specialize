From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_40b60100cc6e32c78955.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "40b60100cc6e32c789554b3b3ca8a389fe8788182f132f83a21f655208c03b72".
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
End GuardMutation_40b60100cc6e32c78955.

Print Assumptions GuardMutation_40b60100cc6e32c78955.safe_relaxation.
Print Assumptions
  GuardMutation_40b60100cc6e32c78955.relaxation_strictly_extends_original_guard.
