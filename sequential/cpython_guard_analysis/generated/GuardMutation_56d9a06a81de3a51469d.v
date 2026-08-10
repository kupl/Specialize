From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_56d9a06a81de3a51469d.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "56d9a06a81de3a51469d8d0cd0dd395d19b9e0dd5a43b1cc379af4fca9ebafae".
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
End GuardMutation_56d9a06a81de3a51469d.

Print Assumptions GuardMutation_56d9a06a81de3a51469d.safe_relaxation.
Print Assumptions
  GuardMutation_56d9a06a81de3a51469d.relaxation_strictly_extends_original_guard.
