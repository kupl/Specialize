From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_c41d34d1030f2a7e6b15.
  Import CPythonSubscript.

  Definition mutation_identity : string := "c41d34d1030f2a7e6b1556e11fb9d6bc6ae5495a0e72cd245164f93834e832e1".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_c41d34d1030f2a7e6b15.

Print Assumptions GuardMutation_c41d34d1030f2a7e6b15.safe_relaxation.
