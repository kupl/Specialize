From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5a43d00da512e330081c.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "5a43d00da512e330081c31c7e869c098bf56bcb8770f134a9c6c44614e653ced".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_5a43d00da512e330081c.

Print Assumptions GuardMutation_5a43d00da512e330081c.guard_necessary.
