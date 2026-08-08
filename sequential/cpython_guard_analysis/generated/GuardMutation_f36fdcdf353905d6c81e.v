From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_f36fdcdf353905d6c81e.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "f36fdcdf353905d6c81e6eaf0bc4607e5b4ab290f661e4cc1ee37c07f99550b9".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_f36fdcdf353905d6c81e.

Print Assumptions GuardMutation_f36fdcdf353905d6c81e.safe_relaxation.
