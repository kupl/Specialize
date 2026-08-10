From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_3dc378561dbf3c9e54b3.
  Import CPythonSubscript.

  Definition mutation_identity : string := "3dc378561dbf3c9e54b327a77d1a6595cef09a48204424337b04ee98b08a3883".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_3dc378561dbf3c9e54b3.

Print Assumptions GuardMutation_3dc378561dbf3c9e54b3.safe_relaxation.
