From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_f9a992cd6c0493ae39f7.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "f9a992cd6c0493ae39f7429d5131d79b8e72f41649bf908b24067b199585dc10".

  Theorem guard_necessary : consuming_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary_consuming. Qed.
End GuardMutation_f9a992cd6c0493ae39f7.

Print Assumptions GuardMutation_f9a992cd6c0493ae39f7.guard_necessary.
