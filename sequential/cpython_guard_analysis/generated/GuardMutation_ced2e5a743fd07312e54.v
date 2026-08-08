From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ced2e5a743fd07312e54.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "ced2e5a743fd07312e549961b5964900a7694da49cf665c81a131836f47207cc".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_ced2e5a743fd07312e54.

Print Assumptions GuardMutation_ced2e5a743fd07312e54.guard_necessary.
