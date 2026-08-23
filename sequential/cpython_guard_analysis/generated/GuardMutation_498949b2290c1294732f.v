From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_498949b2290c1294732f.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "498949b2290c1294732f62141ae942cae344453801cd7e80cd3a621630e10bec".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_498949b2290c1294732f.

Print Assumptions GuardMutation_498949b2290c1294732f.safe_relaxation.
