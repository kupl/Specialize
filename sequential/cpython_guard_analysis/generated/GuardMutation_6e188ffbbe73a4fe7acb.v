From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_6e188ffbbe73a4fe7acb.
  Import CPythonSubscript.

  Definition mutation_identity : string := "6e188ffbbe73a4fe7acb78c9ab4b9b351497c1348edac667a683e58afc31d5ec".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_6e188ffbbe73a4fe7acb.

Print Assumptions GuardMutation_6e188ffbbe73a4fe7acb.safe_relaxation.
