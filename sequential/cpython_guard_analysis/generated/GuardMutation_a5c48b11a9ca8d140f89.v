From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_a5c48b11a9ca8d140f89.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a5c48b11a9ca8d140f89617ba069d82daacc941c2c5356084053b7084f60226a".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_a5c48b11a9ca8d140f89.

Print Assumptions GuardMutation_a5c48b11a9ca8d140f89.safe_relaxation.
