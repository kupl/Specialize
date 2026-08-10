From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_9b6d6ad41736c81e0182.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "9b6d6ad41736c81e0182b0d58703b09d865f9371fae634f56241eeb7137142c2".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_9b6d6ad41736c81e0182.

Print Assumptions GuardMutation_9b6d6ad41736c81e0182.safe_relaxation.
