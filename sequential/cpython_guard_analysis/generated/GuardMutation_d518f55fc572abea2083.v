From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_d518f55fc572abea2083.
  Import CPythonSubscript.

  Definition mutation_identity : string := "d518f55fc572abea20833476751bbe1a5bb199e039dc4070352b372d000c0cb5".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_d518f55fc572abea2083.

Print Assumptions GuardMutation_d518f55fc572abea2083.safe_relaxation.
