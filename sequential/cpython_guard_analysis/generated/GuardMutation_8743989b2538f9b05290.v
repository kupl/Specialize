From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8743989b2538f9b05290.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8743989b2538f9b05290467d33dd5869c7dc3f968b1b5e5ccc64338044c70e31".

  Theorem guard_necessary : consuming_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary_consuming. Qed.
End GuardMutation_8743989b2538f9b05290.

Print Assumptions GuardMutation_8743989b2538f9b05290.guard_necessary.
