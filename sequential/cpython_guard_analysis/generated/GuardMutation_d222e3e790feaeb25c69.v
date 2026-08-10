From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_d222e3e790feaeb25c69.
  Import CPythonSubscript.

  Definition mutation_identity : string := "d222e3e790feaeb25c69a720bec45cf468a2cb8bfe08f014ae775ac648918745".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_d222e3e790feaeb25c69.

Print Assumptions GuardMutation_d222e3e790feaeb25c69.safe_relaxation.
