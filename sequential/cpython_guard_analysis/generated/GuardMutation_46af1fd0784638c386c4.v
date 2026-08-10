From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_46af1fd0784638c386c4.
  Import CPythonSubscript.

  Definition mutation_identity : string := "46af1fd0784638c386c44b324feec4481119f7032508bd7ba2ac59373c94f3f7".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_46af1fd0784638c386c4.

Print Assumptions GuardMutation_46af1fd0784638c386c4.safe_relaxation.
