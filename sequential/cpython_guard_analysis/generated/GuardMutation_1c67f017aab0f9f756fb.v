From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_1c67f017aab0f9f756fb.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "1c67f017aab0f9f756fbe517eafc6648280f86514fafb39b07620e4a0f378b5e".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_1c67f017aab0f9f756fb.

Print Assumptions GuardMutation_1c67f017aab0f9f756fb.guard_necessary.
