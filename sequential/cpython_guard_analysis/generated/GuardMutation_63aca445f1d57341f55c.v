From Stdlib Require Import List String.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_63aca445f1d57341f55c.
  Import CPythonBinaryOpExtend.

  Definition mutation_identity : string := "63aca445f1d57341f55c4fcfb391607a276e0bea219ba34c8307e3cab722b871".

  Theorem guard_necessary :
    guard_extend_without_match descriptor_mismatch_state = true /\
    guard_extend descriptor_mismatch_state = false /\
    ~ contextual_refinement
        (specialized_extend_without_match descriptor_mismatch_state)
        (generic_binary_op descriptor_mismatch_state).
  Proof. exact descriptor_match_guard_is_necessary. Qed.
End GuardMutation_63aca445f1d57341f55c.

Print Assumptions GuardMutation_63aca445f1d57341f55c.guard_necessary.
