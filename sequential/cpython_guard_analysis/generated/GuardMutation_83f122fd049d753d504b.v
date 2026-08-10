From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_83f122fd049d753d504b.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "83f122fd049d753d504b76e32205dd7db1b5c969347af827b0f8c1a2ae21d5bc".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_83f122fd049d753d504b.

Print Assumptions GuardMutation_83f122fd049d753d504b.guard_necessary.
