From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_ec3471eda933ecf167a0.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "ec3471eda933ecf167a025f02ccb6e491504285b0a65a7beba98c6d0abdd2dbf".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_ec3471eda933ecf167a0.

Print Assumptions GuardMutation_ec3471eda933ecf167a0.guard_necessary.
