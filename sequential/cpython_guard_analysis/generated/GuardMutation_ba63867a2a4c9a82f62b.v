From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_ba63867a2a4c9a82f62b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "ba63867a2a4c9a82f62b134f933898106daa034dd12d59137b8503db7c0af7dc".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListNonnegativeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListNonnegativeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_ba63867a2a4c9a82f62b.

Print Assumptions GuardMutation_ba63867a2a4c9a82f62b.safe_relaxation.
