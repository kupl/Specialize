From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_91e022a1f08d3a82583e.
  Import CPythonSubscript.

  Definition mutation_identity : string := "91e022a1f08d3a82583ee985c286fb5eeed6c0c01b9bf59f69a269ec64f448c7".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_91e022a1f08d3a82583e.

Print Assumptions GuardMutation_91e022a1f08d3a82583e.safe_relaxation.
