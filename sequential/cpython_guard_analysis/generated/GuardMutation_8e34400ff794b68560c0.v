From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8e34400ff794b68560c0.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8e34400ff794b68560c0649e17502e515ca7bf190b6af1c6dc0646cbbb4b325f".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_8e34400ff794b68560c0.

Print Assumptions GuardMutation_8e34400ff794b68560c0.guard_necessary.
