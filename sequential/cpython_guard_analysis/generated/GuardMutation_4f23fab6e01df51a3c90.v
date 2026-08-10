From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4f23fab6e01df51a3c90.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4f23fab6e01df51a3c90515bf4e8c84bead3ff1d6b48310b4a66ce67a0348d2c".

  Theorem guard_necessary : consuming_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary_consuming. Qed.
End GuardMutation_4f23fab6e01df51a3c90.

Print Assumptions GuardMutation_4f23fab6e01df51a3c90.guard_necessary.
