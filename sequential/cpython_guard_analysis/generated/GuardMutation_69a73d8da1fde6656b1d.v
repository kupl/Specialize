From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_69a73d8da1fde6656b1d.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "69a73d8da1fde6656b1d89aab67235cc2c31a15ec72ce4f42abdd62ccd31a302".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_69a73d8da1fde6656b1d.

Print Assumptions GuardMutation_69a73d8da1fde6656b1d.guard_necessary.
