From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_5a5699809f8fe870c7b4.
  Import CPythonSubscript.

  Definition mutation_identity : string := "5a5699809f8fe870c7b42a42dbed2a859e6addb90259b152c4f29096fa48e770".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_5a5699809f8fe870c7b4.

Print Assumptions GuardMutation_5a5699809f8fe870c7b4.safe_relaxation.
