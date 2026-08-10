From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_08b0dcbd788e9deb37d6.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "08b0dcbd788e9deb37d68b8b61ae073193bde498ea46a6999a8007162df26fe7".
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
End GuardMutation_08b0dcbd788e9deb37d6.

Print Assumptions GuardMutation_08b0dcbd788e9deb37d6.safe_relaxation.
Print Assumptions
  GuardMutation_08b0dcbd788e9deb37d6.relaxation_strictly_extends_original_guard.
