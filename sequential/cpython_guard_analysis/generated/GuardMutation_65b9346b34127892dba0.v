From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_65b9346b34127892dba0.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "65b9346b34127892dba036abd9fe220c6097a5b21db265e897455088016d97ab".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_65b9346b34127892dba0.

Print Assumptions GuardMutation_65b9346b34127892dba0.guard_necessary.
