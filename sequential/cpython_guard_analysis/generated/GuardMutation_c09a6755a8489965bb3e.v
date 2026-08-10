From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c09a6755a8489965bb3e.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "c09a6755a8489965bb3ed5ea008280d45b7987a874a7e8cb5faa82ac21f8e7b6".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_c09a6755a8489965bb3e.

Print Assumptions GuardMutation_c09a6755a8489965bb3e.guard_necessary.
