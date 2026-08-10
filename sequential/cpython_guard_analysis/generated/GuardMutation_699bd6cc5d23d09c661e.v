From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_699bd6cc5d23d09c661e.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "699bd6cc5d23d09c661ed31296cf8d48b9ae74e03b16a9cfb23de0d8cf194ae0".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_699bd6cc5d23d09c661e.

Print Assumptions GuardMutation_699bd6cc5d23d09c661e.guard_necessary.
