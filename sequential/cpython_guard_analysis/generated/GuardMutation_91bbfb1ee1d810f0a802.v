From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_91bbfb1ee1d810f0a802.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "91bbfb1ee1d810f0a802896d9accf8b93349ec165524d658f8ee2f5738fdc960".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_91bbfb1ee1d810f0a802.

Print Assumptions GuardMutation_91bbfb1ee1d810f0a802.guard_necessary.
