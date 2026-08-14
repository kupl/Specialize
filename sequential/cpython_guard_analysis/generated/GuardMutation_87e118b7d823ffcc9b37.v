From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_87e118b7d823ffcc9b37.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "87e118b7d823ffcc9b37cdaf7d1c49cc731956091d026160b7b831f8e6257e63".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_87e118b7d823ffcc9b37.

Print Assumptions GuardMutation_87e118b7d823ffcc9b37.guard_necessary.
