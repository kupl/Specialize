From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_b196481930386fdd445a.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "b196481930386fdd445afaaa95101cfc0f9d6d60f30190efafe230188f9b2ed7".

  Theorem guard_necessary : direct_guard_necessary GuardSelfNull.
  Proof. exact self_null_guard_necessary. Qed.
End GuardMutation_b196481930386fdd445a.

Print Assumptions GuardMutation_b196481930386fdd445a.guard_necessary.
