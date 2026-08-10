From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_c5b7ff81094d02b7bdd9.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "c5b7ff81094d02b7bdd96eb3a76e90b29ac7e87ba945b16ca7c2bf140b406003".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_c5b7ff81094d02b7bdd9.

Print Assumptions GuardMutation_c5b7ff81094d02b7bdd9.guard_necessary.
