From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_5549a94cae9d8cc95e32.
  Import CPythonSubscript.

  Definition mutation_identity : string := "5549a94cae9d8cc95e3276ad6d15967331d7651aafae127e90f6976481b4f447".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_5549a94cae9d8cc95e32.

Print Assumptions GuardMutation_5549a94cae9d8cc95e32.safe_relaxation.
