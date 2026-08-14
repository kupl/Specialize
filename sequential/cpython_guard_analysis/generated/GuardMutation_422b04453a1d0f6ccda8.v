From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_422b04453a1d0f6ccda8.
  Import CPythonSubscript.

  Definition mutation_identity : string := "422b04453a1d0f6ccda8adfb1b4991e7cc5ba2686360301af304954adc000f1f".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListNonnegativeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListNonnegativeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_422b04453a1d0f6ccda8.

Print Assumptions GuardMutation_422b04453a1d0f6ccda8.safe_relaxation.
