From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_2a502a935791dbc98f60.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "2a502a935791dbc98f603ca2babcb7f14141d52250085519d7e6e788420f5d13".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_2a502a935791dbc98f60.

Print Assumptions GuardMutation_2a502a935791dbc98f60.guard_necessary.
