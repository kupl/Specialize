From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_a357d42f6373d24e8373.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "a357d42f6373d24e8373ca9272b11f7d735f3ea45a1fef6d824735fc248dbb7b".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_a357d42f6373d24e8373.

Print Assumptions GuardMutation_a357d42f6373d24e8373.guard_necessary.
