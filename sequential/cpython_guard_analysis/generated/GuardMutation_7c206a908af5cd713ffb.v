From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_7c206a908af5cd713ffb.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "7c206a908af5cd713ffb1eb1ffc845c342b9dc9eb99c3c00a18f2f3639a4ab29".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_7c206a908af5cd713ffb.

Print Assumptions GuardMutation_7c206a908af5cd713ffb.guard_necessary.
