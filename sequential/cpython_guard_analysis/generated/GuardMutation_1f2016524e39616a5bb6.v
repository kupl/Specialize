From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_1f2016524e39616a5bb6.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "1f2016524e39616a5bb68c7c2b24848aab8aa31666533e66be8af3d8e4f557b2".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_1f2016524e39616a5bb6.

Print Assumptions GuardMutation_1f2016524e39616a5bb6.guard_necessary.
