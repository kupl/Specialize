From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_541698f7e4a52a5ecf7f.
  Import CPythonSubscript.

  Definition mutation_identity : string := "541698f7e4a52a5ecf7feda280ad13899a93cdb541eb5cc1e2bdac56622d60d6".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_541698f7e4a52a5ecf7f.

Print Assumptions GuardMutation_541698f7e4a52a5ecf7f.safe_relaxation.
