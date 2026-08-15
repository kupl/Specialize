From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_f25d9f7c0fd60d5a7ae5.
  Import CPythonSubscript.

  Definition mutation_identity : string := "f25d9f7c0fd60d5a7ae58b8b6177e4b9468df4e5779a1bb864745bd970073ad6".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_f25d9f7c0fd60d5a7ae5.

Print Assumptions GuardMutation_f25d9f7c0fd60d5a7ae5.safe_relaxation.
