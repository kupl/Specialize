From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_b9df9d3c955333bea0ef.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "b9df9d3c955333bea0ef91fe3348fac10a21d186eff2af0c67a94c6d172cc714".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_b9df9d3c955333bea0ef.

Print Assumptions GuardMutation_b9df9d3c955333bea0ef.guard_necessary.
