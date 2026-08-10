From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_77043c9eb25c729548fb.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "77043c9eb25c729548fb56a0e369900e655540a83e196656151c01ae14462e72".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_77043c9eb25c729548fb.

Print Assumptions GuardMutation_77043c9eb25c729548fb.guard_necessary.
