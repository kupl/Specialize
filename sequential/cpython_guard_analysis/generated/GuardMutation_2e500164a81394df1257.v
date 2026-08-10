From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_2e500164a81394df1257.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "2e500164a81394df125734888c7d1968db5f92937d20ae58b4759cd355d70197".

  Theorem guard_necessary : direct_guard_necessary GuardTypeVersion.
  Proof. exact type_version_guard_necessary. Qed.
End GuardMutation_2e500164a81394df1257.

Print Assumptions GuardMutation_2e500164a81394df1257.guard_necessary.
