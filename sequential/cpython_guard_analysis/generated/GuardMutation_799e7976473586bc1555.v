From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Open Scope string_scope.

Module GuardMutation_799e7976473586bc1555.
  Import CPythonStoreSubscr.

  Definition mutation_identity : string := "799e7976473586bc155581db8cdad38c977b5bf875efe12682c5b43399432a92".

  Theorem safe_relaxation : forall s,
    weakened_list_guard s = true ->
    contextual_refinement
      (specialized_store_list_weakened s)
      (generic_store_subscr s).
  Proof. exact weakened_list_refinement. Qed.
End GuardMutation_799e7976473586bc1555.

Print Assumptions GuardMutation_799e7976473586bc1555.safe_relaxation.
