From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_439db4a6c8c8ccee96ca.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "439db4a6c8c8ccee96cade0188e8a17c62f0687b9e294cefdecc7b03b0c419ec".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_439db4a6c8c8ccee96ca.

Print Assumptions GuardMutation_439db4a6c8c8ccee96ca.guard_necessary.
