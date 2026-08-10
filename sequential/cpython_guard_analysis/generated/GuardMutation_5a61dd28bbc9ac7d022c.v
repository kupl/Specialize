From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_5a61dd28bbc9ac7d022c.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "5a61dd28bbc9ac7d022c29955d9ab6194faea656591fdce46d18180362515df6".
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
End GuardMutation_5a61dd28bbc9ac7d022c.

Print Assumptions GuardMutation_5a61dd28bbc9ac7d022c.safe_relaxation.
Print Assumptions
  GuardMutation_5a61dd28bbc9ac7d022c.relaxation_strictly_extends_original_guard.
