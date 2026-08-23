From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_3e3fcd0e82a1b73576b1.
  Import CPythonSubscript.

  Definition mutation_identity : string := "3e3fcd0e82a1b73576b1d2c3719e3a11e94e1bab0f92ca89ff947161844dff4c".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_3e3fcd0e82a1b73576b1.

Print Assumptions GuardMutation_3e3fcd0e82a1b73576b1.safe_relaxation.
