From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_27285bc3b449b2f83e4c.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "27285bc3b449b2f83e4ca9daae6cbd6f1b98a1d7b4310ad9d78e74a14502ce91".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_27285bc3b449b2f83e4c.

Print Assumptions GuardMutation_27285bc3b449b2f83e4c.guard_necessary.
