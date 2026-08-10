From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_c5fe34fa536b04911ff2.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "c5fe34fa536b04911ff2f5230c111a17bb0a7d547b010a5bf3745dacd264ade5".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_c5fe34fa536b04911ff2.

Print Assumptions GuardMutation_c5fe34fa536b04911ff2.guard_necessary.
