From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_21d80164fe045167198b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "21d80164fe045167198b5f52092d200bdceac1548269855f9ff1b60039727085".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_21d80164fe045167198b.

Print Assumptions GuardMutation_21d80164fe045167198b.safe_relaxation.
