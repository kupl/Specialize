From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_9c4b3fd5a1b4ab02a8fd.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "9c4b3fd5a1b4ab02a8fd7279629332622336c40404bcd37a4c17b443623f4f4e".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_9c4b3fd5a1b4ab02a8fd.

Print Assumptions GuardMutation_9c4b3fd5a1b4ab02a8fd.guard_necessary.
