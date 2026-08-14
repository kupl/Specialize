From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_ef5ecf891707b7591250.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "ef5ecf891707b759125010b012a1df06f1aa2d28e80f3f00abffc2d75bfa5e32".

  Theorem guard_necessary : consuming_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary_consuming. Qed.
End GuardMutation_ef5ecf891707b7591250.

Print Assumptions GuardMutation_ef5ecf891707b7591250.guard_necessary.
