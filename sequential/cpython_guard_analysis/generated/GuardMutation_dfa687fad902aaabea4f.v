From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_dfa687fad902aaabea4f.
  Import CPythonSubscript.

  Definition mutation_identity : string := "dfa687fad902aaabea4fa43720327ef575f96c2c42fc05aea2c18230698f913d".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_dfa687fad902aaabea4f.

Print Assumptions GuardMutation_dfa687fad902aaabea4f.safe_relaxation.
