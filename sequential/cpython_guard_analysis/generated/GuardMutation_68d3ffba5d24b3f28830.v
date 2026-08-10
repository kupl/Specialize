From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_68d3ffba5d24b3f28830.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "68d3ffba5d24b3f28830c1aff60278bc1b8eee7768d8bf0ded2db3f5bf046812".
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
End GuardMutation_68d3ffba5d24b3f28830.

Print Assumptions GuardMutation_68d3ffba5d24b3f28830.safe_relaxation.
Print Assumptions
  GuardMutation_68d3ffba5d24b3f28830.relaxation_strictly_extends_original_guard.
