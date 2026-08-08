From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_4badd48655d91d44b420.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "4badd48655d91d44b42044d70cb39672e1ba4252dacf8935c2838f5cecf47263".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_4badd48655d91d44b420.

Print Assumptions GuardMutation_4badd48655d91d44b420.guard_necessary.
