From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_1b5d592ed294e825094b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "1b5d592ed294e825094b8dadbf2748309a1c136f8676f991060cabcee49fda1a".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_1b5d592ed294e825094b.

Print Assumptions GuardMutation_1b5d592ed294e825094b.safe_relaxation.
