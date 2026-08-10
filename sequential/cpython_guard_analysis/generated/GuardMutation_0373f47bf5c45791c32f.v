From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_0373f47bf5c45791c32f.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "0373f47bf5c45791c32f903a330bfdaa2313fcf5d71d9d869bc82b0810cd839d".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_0373f47bf5c45791c32f.

Print Assumptions GuardMutation_0373f47bf5c45791c32f.guard_necessary.
