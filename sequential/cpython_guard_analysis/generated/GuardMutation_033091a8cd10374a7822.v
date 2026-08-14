From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_033091a8cd10374a7822.
  Import CPythonSubscript.

  Definition mutation_identity : string := "033091a8cd10374a7822b0a2e8ef5f1b63efef10d1c40202a8d178a99b162eb3".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_033091a8cd10374a7822.

Print Assumptions GuardMutation_033091a8cd10374a7822.safe_relaxation.
