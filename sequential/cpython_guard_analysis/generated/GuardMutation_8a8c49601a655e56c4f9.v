From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_8a8c49601a655e56c4f9.
  Import CPythonSubscript.

  Definition mutation_identity : string := "8a8c49601a655e56c4f9715b35f44de5d02b31bceeae76dc97d697be9ed05b5a".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_8a8c49601a655e56c4f9.

Print Assumptions GuardMutation_8a8c49601a655e56c4f9.safe_relaxation.
