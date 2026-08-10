From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_325442eba4de3b7bf496.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "325442eba4de3b7bf49648d246c291bc0375cde1fd09afacca412c14147bde87".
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
End GuardMutation_325442eba4de3b7bf496.

Print Assumptions GuardMutation_325442eba4de3b7bf496.safe_relaxation.
Print Assumptions
  GuardMutation_325442eba4de3b7bf496.relaxation_strictly_extends_original_guard.
