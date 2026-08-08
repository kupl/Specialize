From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_21355a7d3645d4d4cca5.
  Import CPythonSubscript.

  Definition mutation_identity : string := "21355a7d3645d4d4cca5140303d954139ed5f24a4ecca2261dd3e999da9d87ee".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_21355a7d3645d4d4cca5.

Print Assumptions GuardMutation_21355a7d3645d4d4cca5.safe_relaxation.
