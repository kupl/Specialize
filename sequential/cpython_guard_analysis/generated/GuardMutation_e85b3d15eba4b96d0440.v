From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e85b3d15eba4b96d0440.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "e85b3d15eba4b96d044046c87d4413e96cac39e2520a4fac51705363a8ebfc67".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_e85b3d15eba4b96d0440.

Print Assumptions GuardMutation_e85b3d15eba4b96d0440.guard_necessary.
