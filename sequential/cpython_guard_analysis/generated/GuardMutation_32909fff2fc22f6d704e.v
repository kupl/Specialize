From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_32909fff2fc22f6d704e.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "32909fff2fc22f6d704e4714b8fae9f25b2b805221a5162e7add6c6042c5375f".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_32909fff2fc22f6d704e.

Print Assumptions GuardMutation_32909fff2fc22f6d704e.guard_necessary.
