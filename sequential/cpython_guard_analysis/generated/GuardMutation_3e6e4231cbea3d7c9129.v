From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_3e6e4231cbea3d7c9129.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "3e6e4231cbea3d7c9129ff7db4aebd0937793c2d0b8311c2946f6a333b58a271".

  Theorem guard_necessary : consuming_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary_consuming. Qed.
End GuardMutation_3e6e4231cbea3d7c9129.

Print Assumptions GuardMutation_3e6e4231cbea3d7c9129.guard_necessary.
