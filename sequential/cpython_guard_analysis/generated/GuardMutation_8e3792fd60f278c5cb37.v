From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_8e3792fd60f278c5cb37.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "8e3792fd60f278c5cb3706100141a33eed8b8a4a58449af9c1bad1eab2738174".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_8e3792fd60f278c5cb37.

Print Assumptions GuardMutation_8e3792fd60f278c5cb37.safe_relaxation.
