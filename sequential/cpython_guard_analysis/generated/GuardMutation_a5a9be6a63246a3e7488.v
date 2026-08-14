From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_a5a9be6a63246a3e7488.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a5a9be6a63246a3e748856f271fb4673603e263297fedeb7a8c0e52218081a31".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_a5a9be6a63246a3e7488.

Print Assumptions GuardMutation_a5a9be6a63246a3e7488.safe_relaxation.
