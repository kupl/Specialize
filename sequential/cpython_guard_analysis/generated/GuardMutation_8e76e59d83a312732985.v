From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8e76e59d83a312732985.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8e76e59d83a3127329858528053efd212525fae0efb394340fff01eab424b9d2".

  Theorem guard_necessary : consuming_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary_consuming. Qed.
End GuardMutation_8e76e59d83a312732985.

Print Assumptions GuardMutation_8e76e59d83a312732985.guard_necessary.
