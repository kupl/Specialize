From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_658c91086affca0be06d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "658c91086affca0be06db98546dbaf38777043d436879730fd42dc2228b15bf6".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_658c91086affca0be06d.

Print Assumptions GuardMutation_658c91086affca0be06d.safe_relaxation.
