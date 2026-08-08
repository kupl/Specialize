From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_9eea693beb8604dea5b0.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "9eea693beb8604dea5b0e962598ae6176c5f134a156f8c06461826dfa0835235".

  Theorem guard_necessary : direct_guard_necessary GuardRecursion.
  Proof. exact recursion_guard_necessary. Qed.
End GuardMutation_9eea693beb8604dea5b0.

Print Assumptions GuardMutation_9eea693beb8604dea5b0.guard_necessary.
