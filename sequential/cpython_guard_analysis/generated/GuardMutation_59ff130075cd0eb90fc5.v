From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_59ff130075cd0eb90fc5.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "59ff130075cd0eb90fc5f727400c1c1129ee23b716b09de1121e131550b1fb9b".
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
End GuardMutation_59ff130075cd0eb90fc5.

Print Assumptions GuardMutation_59ff130075cd0eb90fc5.safe_relaxation.
Print Assumptions
  GuardMutation_59ff130075cd0eb90fc5.relaxation_strictly_extends_original_guard.
