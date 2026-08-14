From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_970442cab6f450ea6d6b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "970442cab6f450ea6d6b9c40c647db1fa51cc431bd5f57ed6bb049f4a0087110".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_970442cab6f450ea6d6b.

Print Assumptions GuardMutation_970442cab6f450ea6d6b.safe_relaxation.
