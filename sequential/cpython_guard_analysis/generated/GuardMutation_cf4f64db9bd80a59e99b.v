From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_cf4f64db9bd80a59e99b.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "cf4f64db9bd80a59e99bd1aae5d56564c51c8730ec62424a0232781444ef1e2a".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_cf4f64db9bd80a59e99b.

Print Assumptions GuardMutation_cf4f64db9bd80a59e99b.guard_necessary.
