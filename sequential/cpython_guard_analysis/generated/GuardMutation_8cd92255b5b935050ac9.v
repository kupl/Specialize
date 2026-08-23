From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_8cd92255b5b935050ac9.
  Import CPythonSubscript.

  Definition mutation_identity : string := "8cd92255b5b935050ac92f81b3ae10f0c91bd96abad7efac9443a877cb5290f0".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_8cd92255b5b935050ac9.

Print Assumptions GuardMutation_8cd92255b5b935050ac9.safe_relaxation.
