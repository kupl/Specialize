From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_f4b8b1417283f16f7e97.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "f4b8b1417283f16f7e970d8b00a7a9caae98f1aab261d83852d033670709fecb".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_f4b8b1417283f16f7e97.

Print Assumptions GuardMutation_f4b8b1417283f16f7e97.guard_necessary.
