From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_48d4b236ee9c37d677a4.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "48d4b236ee9c37d677a4151fb0d90882475fe312924c6608449be95b0c8e3f2e".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_48d4b236ee9c37d677a4.

Print Assumptions GuardMutation_48d4b236ee9c37d677a4.guard_necessary.
