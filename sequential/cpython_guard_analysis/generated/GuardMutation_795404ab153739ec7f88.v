From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_795404ab153739ec7f88.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "795404ab153739ec7f88e9249152924d09ed131313733b761895b024368b64fb".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_795404ab153739ec7f88.

Print Assumptions GuardMutation_795404ab153739ec7f88.safe_relaxation.
