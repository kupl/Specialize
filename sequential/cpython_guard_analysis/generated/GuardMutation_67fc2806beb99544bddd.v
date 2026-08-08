From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_67fc2806beb99544bddd.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "67fc2806beb99544bddd83a1075dee3402d76965cea3bc0b5bbb98690f33e633".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_67fc2806beb99544bddd.

Print Assumptions GuardMutation_67fc2806beb99544bddd.guard_necessary.
