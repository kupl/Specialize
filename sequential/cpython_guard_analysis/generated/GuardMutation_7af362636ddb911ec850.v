From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_7af362636ddb911ec850.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "7af362636ddb911ec850f11c322263ff8678fee3c0b979874361d061756c1837".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_7af362636ddb911ec850.

Print Assumptions GuardMutation_7af362636ddb911ec850.safe_relaxation.
