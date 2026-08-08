From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f1fadbabf9326b001259.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "f1fadbabf9326b00125985a4bc3a03951149d70b10412649fbec871244abb3a1".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_f1fadbabf9326b001259.

Print Assumptions GuardMutation_f1fadbabf9326b001259.guard_necessary.
