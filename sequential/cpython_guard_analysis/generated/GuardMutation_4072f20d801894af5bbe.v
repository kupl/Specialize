From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4072f20d801894af5bbe.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4072f20d801894af5bbeaa771df6a157a3dbc4b2c684342f51e1eac8334be712".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_4072f20d801894af5bbe.

Print Assumptions GuardMutation_4072f20d801894af5bbe.guard_necessary.
