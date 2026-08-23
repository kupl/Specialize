From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b3523a903fbb379472c0.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "b3523a903fbb379472c062d1d7fa50916768d773a82966151ca17795114d1da0".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_b3523a903fbb379472c0.

Print Assumptions GuardMutation_b3523a903fbb379472c0.guard_necessary.
