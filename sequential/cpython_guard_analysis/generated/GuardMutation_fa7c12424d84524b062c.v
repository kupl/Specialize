From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Open Scope string_scope.

Module GuardMutation_fa7c12424d84524b062c.
  Import CPythonSubscript.

  Definition mutation_identity : string := "fa7c12424d84524b062cf4d01ba60510ba11fbac19ffd3ad1a30289b231ef867".

  Theorem safe_relaxation : forall s,
    relaxed_index_exactness_guard KListNonnegativeInt s = true ->
    contextual_refinement
      (relaxed_index_exactness_specialized KListNonnegativeInt s)
      (generic_binary_subscr s).
  Proof.
    intros s Hguard.
    apply relaxed_index_exactness_refinement; [reflexivity|exact Hguard].
  Qed.
End GuardMutation_fa7c12424d84524b062c.

Print Assumptions GuardMutation_fa7c12424d84524b062c.safe_relaxation.
