From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fc465d18c6bb3da35d9d.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "fc465d18c6bb3da35d9d80a9d509af113b6f7468897bdb00172c6c58d2e7fb6e".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_fc465d18c6bb3da35d9d.

Print Assumptions GuardMutation_fc465d18c6bb3da35d9d.guard_necessary.
