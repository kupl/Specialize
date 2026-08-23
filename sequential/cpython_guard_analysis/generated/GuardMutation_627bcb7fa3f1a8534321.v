From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_627bcb7fa3f1a8534321.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "627bcb7fa3f1a8534321b61fad9bea719388e71cc3d8a0b83b8f4fd6d147692b".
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
End GuardMutation_627bcb7fa3f1a8534321.

Print Assumptions GuardMutation_627bcb7fa3f1a8534321.safe_relaxation.
Print Assumptions
  GuardMutation_627bcb7fa3f1a8534321.relaxation_strictly_extends_original_guard.
