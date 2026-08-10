From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_fc3db4a1f18570b39aaf.
  Import CPythonSubscript.

  Definition mutation_identity : string := "fc3db4a1f18570b39aaf1bccb1c53af476ce989fe95a4f08c8f9352358253752".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUnicodeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUnicodeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_fc3db4a1f18570b39aaf.

Print Assumptions GuardMutation_fc3db4a1f18570b39aaf.safe_relaxation.
