From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_347bebc939c96ad8e59b.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "347bebc939c96ad8e59b09ea4e66c9e5e8f2f2653d07b967834d43655bd0a44c".

  Theorem guard_necessary : consuming_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary_consuming. Qed.
End GuardMutation_347bebc939c96ad8e59b.

Print Assumptions GuardMutation_347bebc939c96ad8e59b.guard_necessary.
