From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_0f37f202d1b2c3a1ad32.
  Import CPythonSubscript.

  Definition mutation_identity : string := "0f37f202d1b2c3a1ad32fe4856481d373181fc9cb9f8c7292692f937266596f9".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_0f37f202d1b2c3a1ad32.

Print Assumptions GuardMutation_0f37f202d1b2c3a1ad32.safe_relaxation.
