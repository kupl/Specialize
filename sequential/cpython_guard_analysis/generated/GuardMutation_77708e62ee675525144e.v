From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_77708e62ee675525144e.
  Import CPythonSubscript.

  Definition mutation_identity : string := "77708e62ee675525144edcde84b7f06fe3981f5470447fb83e885216355db790".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_77708e62ee675525144e.

Print Assumptions GuardMutation_77708e62ee675525144e.safe_relaxation.
