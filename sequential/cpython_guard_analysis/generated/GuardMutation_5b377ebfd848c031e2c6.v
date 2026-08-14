From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5b377ebfd848c031e2c6.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "5b377ebfd848c031e2c645d081ffa4418dbbd88cc7b3269d0cb4e37274d00655".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_5b377ebfd848c031e2c6.

Print Assumptions GuardMutation_5b377ebfd848c031e2c6.guard_necessary.
