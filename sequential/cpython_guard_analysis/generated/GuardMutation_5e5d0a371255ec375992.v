From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_5e5d0a371255ec375992.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "5e5d0a371255ec375992345c947d1483427194ba0d6f7a26235012ae943c42a5".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_5e5d0a371255ec375992.

Print Assumptions GuardMutation_5e5d0a371255ec375992.guard_necessary.
