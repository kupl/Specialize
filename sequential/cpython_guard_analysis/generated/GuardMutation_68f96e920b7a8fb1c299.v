From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_68f96e920b7a8fb1c299.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "68f96e920b7a8fb1c2992a29f40a14b2151dd1573f6e97f198d16b520dfc3702".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_68f96e920b7a8fb1c299.

Print Assumptions GuardMutation_68f96e920b7a8fb1c299.guard_necessary.
