From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_8bb549ddfdaba6569208.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "8bb549ddfdaba656920805f44820a902b1e6c2a8b58528044ec6fa0229a94826".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_8bb549ddfdaba6569208.

Print Assumptions GuardMutation_8bb549ddfdaba6569208.guard_necessary.
