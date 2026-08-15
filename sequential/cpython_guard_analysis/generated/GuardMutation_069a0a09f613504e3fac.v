From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_069a0a09f613504e3fac.
  Import CPythonSubscript.

  Definition mutation_identity : string := "069a0a09f613504e3face5564a6b4ca3e8f4e2e1167bf60075d3cb51047fa751".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_069a0a09f613504e3fac.

Print Assumptions GuardMutation_069a0a09f613504e3fac.safe_relaxation.
