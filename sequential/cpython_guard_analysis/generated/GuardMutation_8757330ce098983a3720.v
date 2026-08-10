From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8757330ce098983a3720.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8757330ce098983a372084c0677ff277096ad86d90cdb43b4cf076e64255e1a9".

  Theorem guard_necessary : consuming_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary_consuming. Qed.
End GuardMutation_8757330ce098983a3720.

Print Assumptions GuardMutation_8757330ce098983a3720.guard_necessary.
