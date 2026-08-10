From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_5abf48bcf5b2865e7617.
  Import CPythonSubscript.

  Definition mutation_identity : string := "5abf48bcf5b2865e76177546ee9afb2788208232b4a599934b843b5d64d6674c".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_5abf48bcf5b2865e7617.

Print Assumptions GuardMutation_5abf48bcf5b2865e7617.safe_relaxation.
