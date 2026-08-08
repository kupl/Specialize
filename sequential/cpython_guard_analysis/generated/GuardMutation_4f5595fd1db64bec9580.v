From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4f5595fd1db64bec9580.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4f5595fd1db64bec95805f8984159e7eb092cfd83e8bf751151f6e822295b155".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_4f5595fd1db64bec9580.

Print Assumptions GuardMutation_4f5595fd1db64bec9580.guard_necessary.
