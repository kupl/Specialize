From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8773197dd089239eac18.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8773197dd089239eac1843e900b616b07f29177f6e8e4f90756caa21c039d9e8".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_8773197dd089239eac18.

Print Assumptions GuardMutation_8773197dd089239eac18.guard_necessary.
