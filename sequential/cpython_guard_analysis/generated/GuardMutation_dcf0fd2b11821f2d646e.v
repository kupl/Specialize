From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_dcf0fd2b11821f2d646e.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "dcf0fd2b11821f2d646e323b1544b204dac512b253dc38ac200515906e275c9e".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_dcf0fd2b11821f2d646e.

Print Assumptions GuardMutation_dcf0fd2b11821f2d646e.guard_necessary.
