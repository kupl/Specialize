From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_33ba0e3ca04d9393ee3b.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "33ba0e3ca04d9393ee3b6c86f9c44de0474ce2e80e1443e5813fea83e2044cbc".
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
End GuardMutation_33ba0e3ca04d9393ee3b.

Print Assumptions GuardMutation_33ba0e3ca04d9393ee3b.safe_relaxation.
Print Assumptions
  GuardMutation_33ba0e3ca04d9393ee3b.relaxation_strictly_extends_original_guard.
