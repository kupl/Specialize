From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_c91adde322bf5066444f.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "c91adde322bf5066444f6ab1664a5ea6ca51e5ff27eec7f27262624e25772023".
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
End GuardMutation_c91adde322bf5066444f.

Print Assumptions GuardMutation_c91adde322bf5066444f.safe_relaxation.
Print Assumptions
  GuardMutation_c91adde322bf5066444f.relaxation_strictly_extends_original_guard.
