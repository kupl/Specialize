From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_1a0e05a86cd0e63b421d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "1a0e05a86cd0e63b421da49d292280d00adc032c9102f0b9075f52cbb969602d".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KTupleInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KTupleInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_1a0e05a86cd0e63b421d.

Print Assumptions GuardMutation_1a0e05a86cd0e63b421d.safe_relaxation.
