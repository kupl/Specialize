From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_f6013d4c83c9f32f82e1.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "f6013d4c83c9f32f82e10ad1b7195b649dba901104ef39e9e798574d31b60b4d".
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
End GuardMutation_f6013d4c83c9f32f82e1.

Print Assumptions GuardMutation_f6013d4c83c9f32f82e1.safe_relaxation.
Print Assumptions
  GuardMutation_f6013d4c83c9f32f82e1.relaxation_strictly_extends_original_guard.
