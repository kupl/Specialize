From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_6f668945f47cad9a7113.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "6f668945f47cad9a711364f0019719f35b2273c0c9d16c1ca3458bfc488547c5".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_6f668945f47cad9a7113.

Print Assumptions GuardMutation_6f668945f47cad9a7113.guard_necessary.
