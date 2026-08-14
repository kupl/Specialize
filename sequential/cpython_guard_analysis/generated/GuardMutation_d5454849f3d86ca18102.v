From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d5454849f3d86ca18102.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "d5454849f3d86ca18102ffa4e8448a49a5df0b0ef56eb089ae1015648cc0dcb4".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_d5454849f3d86ca18102.

Print Assumptions GuardMutation_d5454849f3d86ca18102.guard_necessary.
