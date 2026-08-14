From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_b5a1af5ffeda5eaa3d22.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "b5a1af5ffeda5eaa3d22ea01451c52163cd7aa296e9648e5e5ae88135abc6318".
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
End GuardMutation_b5a1af5ffeda5eaa3d22.

Print Assumptions GuardMutation_b5a1af5ffeda5eaa3d22.safe_relaxation.
Print Assumptions
  GuardMutation_b5a1af5ffeda5eaa3d22.relaxation_strictly_extends_original_guard.
