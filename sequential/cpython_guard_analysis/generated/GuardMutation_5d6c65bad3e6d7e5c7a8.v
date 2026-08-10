From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_5d6c65bad3e6d7e5c7a8.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "5d6c65bad3e6d7e5c7a8de221efb7c87d12c732f5497cd144990e5c02c097755".

  Theorem guard_necessary : consuming_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary_consuming. Qed.
End GuardMutation_5d6c65bad3e6d7e5c7a8.

Print Assumptions GuardMutation_5d6c65bad3e6d7e5c7a8.guard_necessary.
