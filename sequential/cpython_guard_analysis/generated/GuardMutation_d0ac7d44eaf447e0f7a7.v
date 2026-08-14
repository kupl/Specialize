From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_d0ac7d44eaf447e0f7a7.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "d0ac7d44eaf447e0f7a7f38261098ac5fc9e1555f1d1c407eb7783c91f7ee448".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_d0ac7d44eaf447e0f7a7.

Print Assumptions GuardMutation_d0ac7d44eaf447e0f7a7.guard_necessary.
