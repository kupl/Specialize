From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_b1d060ba34ea349cd596.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "b1d060ba34ea349cd5961eb01ffd47ceb615bbe5e5e2e58acebba52de3022042".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_b1d060ba34ea349cd596.

Print Assumptions GuardMutation_b1d060ba34ea349cd596.guard_necessary.
