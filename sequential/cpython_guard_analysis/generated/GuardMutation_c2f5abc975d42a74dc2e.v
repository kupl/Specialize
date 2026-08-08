From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_c2f5abc975d42a74dc2e.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "c2f5abc975d42a74dc2e9c6bd291a9accacc005a61e3ce2a4f916e884c509653".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_c2f5abc975d42a74dc2e.

Print Assumptions GuardMutation_c2f5abc975d42a74dc2e.guard_necessary.
