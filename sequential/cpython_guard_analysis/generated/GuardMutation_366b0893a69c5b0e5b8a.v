From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_366b0893a69c5b0e5b8a.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "366b0893a69c5b0e5b8a369123ecc0ad17cc5e179c4099234de81418ad4bc835".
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
End GuardMutation_366b0893a69c5b0e5b8a.

Print Assumptions GuardMutation_366b0893a69c5b0e5b8a.safe_relaxation.
Print Assumptions
  GuardMutation_366b0893a69c5b0e5b8a.relaxation_strictly_extends_original_guard.
