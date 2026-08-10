From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_201272737172f1f2b69a.
  Import CPythonSubscript.

  Definition mutation_identity : string := "201272737172f1f2b69ae2b97c9a1d72f1045473a2a578302a4da43dcf494983".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_201272737172f1f2b69a.

Print Assumptions GuardMutation_201272737172f1f2b69a.safe_relaxation.
