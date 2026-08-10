From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_0e9d11ca82fd4bd44c68.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "0e9d11ca82fd4bd44c68ea3bfe104c47150963f72b08a853c2a82a9f9c6e6761".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_0e9d11ca82fd4bd44c68.

Print Assumptions GuardMutation_0e9d11ca82fd4bd44c68.guard_necessary.
