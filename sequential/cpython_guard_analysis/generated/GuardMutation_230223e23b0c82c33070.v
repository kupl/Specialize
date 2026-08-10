From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_230223e23b0c82c33070.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "230223e23b0c82c33070f20f2657a71ee57770099afea1444939f38f17796de1".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_230223e23b0c82c33070.

Print Assumptions GuardMutation_230223e23b0c82c33070.guard_necessary.
