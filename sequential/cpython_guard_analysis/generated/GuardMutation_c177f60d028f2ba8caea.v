From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_c177f60d028f2ba8caea.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "c177f60d028f2ba8caea9c3339010dd6615c425558fe6580c627a53ceaf8a709".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_c177f60d028f2ba8caea.

Print Assumptions GuardMutation_c177f60d028f2ba8caea.safe_relaxation.
