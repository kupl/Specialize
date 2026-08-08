From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_acc5a448a11705e703b9.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "acc5a448a11705e703b9199c5654aa06a7a945299a542309c14e3db73e0839df".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_acc5a448a11705e703b9.

Print Assumptions GuardMutation_acc5a448a11705e703b9.guard_necessary.
