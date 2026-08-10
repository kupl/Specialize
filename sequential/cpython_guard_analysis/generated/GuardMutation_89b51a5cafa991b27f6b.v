From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_89b51a5cafa991b27f6b.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "89b51a5cafa991b27f6bd3e54da81af7579b5712c8545788f87debefe46d005e".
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
End GuardMutation_89b51a5cafa991b27f6b.

Print Assumptions GuardMutation_89b51a5cafa991b27f6b.safe_relaxation.
Print Assumptions
  GuardMutation_89b51a5cafa991b27f6b.relaxation_strictly_extends_original_guard.
