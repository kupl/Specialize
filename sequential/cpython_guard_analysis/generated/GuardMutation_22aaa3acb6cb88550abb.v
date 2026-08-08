From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_22aaa3acb6cb88550abb.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "22aaa3acb6cb88550abbf2c0e1153f18672fd26baa15b3ee98abcbf58dc0e443".

  Theorem guard_necessary : consuming_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary_consuming. Qed.
End GuardMutation_22aaa3acb6cb88550abb.

Print Assumptions GuardMutation_22aaa3acb6cb88550abb.guard_necessary.
