From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_e80df4dd72cdeaaed1ff.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "e80df4dd72cdeaaed1ff77479e1f52d56001b16e1f3e84388a53a5314d29a3cb".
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
End GuardMutation_e80df4dd72cdeaaed1ff.

Print Assumptions GuardMutation_e80df4dd72cdeaaed1ff.safe_relaxation.
Print Assumptions
  GuardMutation_e80df4dd72cdeaaed1ff.relaxation_strictly_extends_original_guard.
