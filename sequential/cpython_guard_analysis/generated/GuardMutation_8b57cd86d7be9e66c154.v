From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_8b57cd86d7be9e66c154.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "8b57cd86d7be9e66c1541ab57a90828c9a18adabc1ff7e66310179a18b70d242".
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
End GuardMutation_8b57cd86d7be9e66c154.

Print Assumptions GuardMutation_8b57cd86d7be9e66c154.safe_relaxation.
Print Assumptions
  GuardMutation_8b57cd86d7be9e66c154.relaxation_strictly_extends_original_guard.
