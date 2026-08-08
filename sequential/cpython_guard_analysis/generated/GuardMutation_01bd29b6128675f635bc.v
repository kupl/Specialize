From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_01bd29b6128675f635bc.
  Import CPythonSubscript.

  Definition mutation_identity : string := "01bd29b6128675f635bc349d9b45adf7d38c71ecaae52c6ebfe1f3f9e7612696".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUnicodeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUnicodeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_01bd29b6128675f635bc.

Print Assumptions GuardMutation_01bd29b6128675f635bc.safe_relaxation.
