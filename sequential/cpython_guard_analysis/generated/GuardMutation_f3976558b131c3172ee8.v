From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_f3976558b131c3172ee8.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "f3976558b131c3172ee8c4ff0955641a7f2dfbe9e11c1ae7f3625af6f086691a".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_f3976558b131c3172ee8.

Print Assumptions GuardMutation_f3976558b131c3172ee8.guard_necessary.
