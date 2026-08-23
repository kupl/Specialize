From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_9cdc8419c916db03ca97.
  Import CPythonSubscript.

  Definition mutation_identity : string := "9cdc8419c916db03ca970c612d86bc9d343d1940bb8a10f36f3451ad0d1abbb4".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_9cdc8419c916db03ca97.

Print Assumptions GuardMutation_9cdc8419c916db03ca97.safe_relaxation.
