From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_64096d542feb82f21aec.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "64096d542feb82f21aec91d3799cb15488a070139b13c064f7a65bf9f0d59752".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_64096d542feb82f21aec.

Print Assumptions GuardMutation_64096d542feb82f21aec.guard_necessary.
