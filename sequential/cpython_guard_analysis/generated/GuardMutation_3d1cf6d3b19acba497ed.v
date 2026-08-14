From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_3d1cf6d3b19acba497ed.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "3d1cf6d3b19acba497ed137f9a049bacb7398fbcd69efe89e20525d5ee7621f2".

  Theorem guard_necessary : direct_guard_necessary GuardStackSpace.
  Proof. exact stack_space_guard_necessary. Qed.
End GuardMutation_3d1cf6d3b19acba497ed.

Print Assumptions GuardMutation_3d1cf6d3b19acba497ed.guard_necessary.
