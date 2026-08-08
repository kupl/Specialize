From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_e161a939e686bc52be17.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "e161a939e686bc52be17ddd95a5f8d2db9f5ad90b4dc483ac4382fdccefd2bbe".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_e161a939e686bc52be17.

Print Assumptions GuardMutation_e161a939e686bc52be17.guard_necessary.
