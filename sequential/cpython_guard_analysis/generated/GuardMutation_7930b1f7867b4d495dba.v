From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallRecursionThreshold.

Open Scope string_scope.

Module GuardMutation_7930b1f7867b4d495dba.
  Import CPythonCallRecursionThreshold.

  Definition mutation_identity : string := "7930b1f7867b4d495dba7b590fd91040f58917bf5d17c4b64ef1ec899dbae2fe".
  Definition required_frame_transfers : nat := 1.

  Theorem safe_relaxation :
    forall remaining,
      relaxed_guard remaining = true ->
      contextual_refinement
        (specialized_transfer required_frame_transfers remaining)
        (generic_transfer required_frame_transfers remaining).
  Proof. exact one_frame_relaxed_refinement. Qed.

  Theorem relaxation_strictly_extends_original_guard :
    relaxed_guard 1 = true /\ original_guard 1 = false.
  Proof. exact CPythonCallRecursionThreshold.relaxation_strictly_extends_original_guard. Qed.
End GuardMutation_7930b1f7867b4d495dba.

Print Assumptions GuardMutation_7930b1f7867b4d495dba.safe_relaxation.
Print Assumptions
  GuardMutation_7930b1f7867b4d495dba.relaxation_strictly_extends_original_guard.
