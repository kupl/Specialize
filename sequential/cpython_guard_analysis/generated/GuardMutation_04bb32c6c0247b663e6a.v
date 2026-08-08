From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_04bb32c6c0247b663e6a.
  Import CPythonSubscript.

  Definition mutation_identity : string := "04bb32c6c0247b663e6ace0b82e6d166c476b4a296abde7f1bbbaece483bd797".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_04bb32c6c0247b663e6a.

Print Assumptions GuardMutation_04bb32c6c0247b663e6a.safe_relaxation.
