From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_f693d9dc4fcb3a6f3277.
  Import CPythonSubscript.

  Definition mutation_identity : string := "f693d9dc4fcb3a6f32777596e1878bf1bb6243763b200947dcb8f39ad0433af3".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KUnicodeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KUnicodeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_f693d9dc4fcb3a6f3277.

Print Assumptions GuardMutation_f693d9dc4fcb3a6f3277.safe_relaxation.
