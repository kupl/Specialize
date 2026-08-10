From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_3ba2b4bcbe08270af129.
  Import CPythonSubscript.

  Definition mutation_identity : string := "3ba2b4bcbe08270af1292fb8eb969244e6a58804f463fb5d25bdde5f2187092e".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_3ba2b4bcbe08270af129.

Print Assumptions GuardMutation_3ba2b4bcbe08270af129.safe_relaxation.
