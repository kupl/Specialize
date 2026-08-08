From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_5f35aa6b442de282338f.
  Import CPythonSubscript.

  Definition mutation_identity : string := "5f35aa6b442de282338f55296dc53d6b6120d615f55d8e2bc2c9711701b9041a".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_5f35aa6b442de282338f.

Print Assumptions GuardMutation_5f35aa6b442de282338f.safe_relaxation.
