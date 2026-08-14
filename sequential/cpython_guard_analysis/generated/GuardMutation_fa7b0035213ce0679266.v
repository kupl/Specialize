From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_fa7b0035213ce0679266.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "fa7b0035213ce067926609f7ab1a69bc7174300400e75828ea7066a29625046b".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_fa7b0035213ce0679266.

Print Assumptions GuardMutation_fa7b0035213ce0679266.guard_necessary.
