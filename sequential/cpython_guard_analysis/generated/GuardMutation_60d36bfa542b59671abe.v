From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_60d36bfa542b59671abe.
  Import CPythonSubscript.

  Definition mutation_identity : string := "60d36bfa542b59671abe27fe26620a47d8ea30c84e3a29f66617866f26571ecc".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KStrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KStrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_60d36bfa542b59671abe.

Print Assumptions GuardMutation_60d36bfa542b59671abe.safe_relaxation.
