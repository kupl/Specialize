From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_5dfee211ebd32c2953bc.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "5dfee211ebd32c2953bc6029de5f77bd3fded58ce9fa27c0aa78d291870eec67".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_5dfee211ebd32c2953bc.

Print Assumptions GuardMutation_5dfee211ebd32c2953bc.safe_relaxation.
