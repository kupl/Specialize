From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_e4f94baa22155efdcb79.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "e4f94baa22155efdcb793aaa0bd65537621fdf3c66720d0c855f49b9abb3d526".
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
End GuardMutation_e4f94baa22155efdcb79.

Print Assumptions GuardMutation_e4f94baa22155efdcb79.safe_relaxation.
Print Assumptions
  GuardMutation_e4f94baa22155efdcb79.relaxation_strictly_extends_original_guard.
