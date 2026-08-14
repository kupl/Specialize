From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_96d8ed2680294e531c9c.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "96d8ed2680294e531c9c8c7adc742f25dd2469ebfe8525c924dd54835ba453b9".

  Theorem guard_necessary : consuming_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary_consuming. Qed.
End GuardMutation_96d8ed2680294e531c9c.

Print Assumptions GuardMutation_96d8ed2680294e531c9c.guard_necessary.
