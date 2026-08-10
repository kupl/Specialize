From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_42b32df8f9f6ef33750a.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "42b32df8f9f6ef33750aa044af4992ee551c0ef3bb171e4cc6a417d5fe731312".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_42b32df8f9f6ef33750a.

Print Assumptions GuardMutation_42b32df8f9f6ef33750a.safe_relaxation.
