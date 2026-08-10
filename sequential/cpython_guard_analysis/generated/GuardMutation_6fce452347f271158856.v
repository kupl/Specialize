From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_6fce452347f271158856.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "6fce452347f2711588569be045ab57c51cfed0ba1152dc85b049624140e9260c".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_6fce452347f271158856.

Print Assumptions GuardMutation_6fce452347f271158856.guard_necessary.
