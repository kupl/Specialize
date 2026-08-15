From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_897017d31b5095adbc0d.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "897017d31b5095adbc0d8d3101e6282ed5ff93103710843f11b5b85ab73fbdc6".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_897017d31b5095adbc0d.

Print Assumptions GuardMutation_897017d31b5095adbc0d.guard_necessary.
