From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_ef14e01f7861a314435b.
  Import CPythonSubscript.

  Definition mutation_identity : string := "ef14e01f7861a314435b771532f7adf62680ea336c85250508b7b79caf009349".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUstrInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUstrInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_ef14e01f7861a314435b.

Print Assumptions GuardMutation_ef14e01f7861a314435b.safe_relaxation.
