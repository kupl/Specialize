From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_908770f7433be96488ab.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "908770f7433be96488ab1490256d24de3f4b3b72465e2dde0878bba605c908f3".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_908770f7433be96488ab.

Print Assumptions GuardMutation_908770f7433be96488ab.guard_necessary.
