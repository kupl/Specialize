From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_5a4b5fa2aa8345aa3b6c.
  Import CPythonSubscript.

  Definition mutation_identity : string := "5a4b5fa2aa8345aa3b6cbf25cc8f1d476b1035c63d6fd7131ade1a359731d793".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_5a4b5fa2aa8345aa3b6c.

Print Assumptions GuardMutation_5a4b5fa2aa8345aa3b6c.safe_relaxation.
