From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_732a259a9a3a218ff42d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "732a259a9a3a218ff42dcc0e9a3ef0dec8c66a3e35293e4357443f83cc90ef75".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_732a259a9a3a218ff42d.

Print Assumptions GuardMutation_732a259a9a3a218ff42d.safe_relaxation.
