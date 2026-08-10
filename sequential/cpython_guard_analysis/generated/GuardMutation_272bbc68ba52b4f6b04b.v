From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_272bbc68ba52b4f6b04b.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "272bbc68ba52b4f6b04b53b2f365c6814b65061b11fe5e169dce656d703fc779".
  Definition required_frame_transfers : nat := 2.

  Theorem guard_necessary :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer required_frame_transfers 1)
        (generic_transfer required_frame_transfers 1).
  Proof. exact two_frame_relaxation_refuted. Qed.
End GuardMutation_272bbc68ba52b4f6b04b.

Print Assumptions GuardMutation_272bbc68ba52b4f6b04b.guard_necessary.
