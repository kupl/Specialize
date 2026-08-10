From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_6d3b89737eba406f4faf.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "6d3b89737eba406f4faf6f251813c150cd63ea41b24680ed0a22816e60f2da29".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_6d3b89737eba406f4faf.

Print Assumptions GuardMutation_6d3b89737eba406f4faf.guard_necessary.
