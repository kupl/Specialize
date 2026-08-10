From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_99538ff93aa3054c6985.
  Import CPythonSubscript.

  Definition mutation_identity : string := "99538ff93aa3054c6985ba9a0d0b806edb8d84f2bf094017218017e91a76c375".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_99538ff93aa3054c6985.

Print Assumptions GuardMutation_99538ff93aa3054c6985.safe_relaxation.
