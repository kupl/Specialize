From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_3e7d14fd335d93948f82.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "3e7d14fd335d93948f82b994d90b4e03dca57d623b4365820d08e34202896c89".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_3e7d14fd335d93948f82.

Print Assumptions GuardMutation_3e7d14fd335d93948f82.guard_necessary.
