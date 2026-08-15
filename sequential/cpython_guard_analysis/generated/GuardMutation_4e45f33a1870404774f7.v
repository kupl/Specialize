From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_4e45f33a1870404774f7.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "4e45f33a1870404774f765b24e37d015fdfeaa3cd5eda1653a720fe26d93ccbc".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_4e45f33a1870404774f7.

Print Assumptions GuardMutation_4e45f33a1870404774f7.guard_necessary.
