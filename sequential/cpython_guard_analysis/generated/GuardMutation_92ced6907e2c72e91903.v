From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_92ced6907e2c72e91903.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "92ced6907e2c72e9190393abbf1538c11ef21163f8e11d0c95fbda0486a59ff3".

  Theorem guard_necessary : consuming_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary_consuming. Qed.
End GuardMutation_92ced6907e2c72e91903.

Print Assumptions GuardMutation_92ced6907e2c72e91903.guard_necessary.
