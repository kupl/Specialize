From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_dcc6d9dcc8fbbe5100c6.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "dcc6d9dcc8fbbe5100c655fb83a1c215f6b51aa5cb10f3dbeb3c0fcfc9009bf9".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_dcc6d9dcc8fbbe5100c6.

Print Assumptions GuardMutation_dcc6d9dcc8fbbe5100c6.guard_necessary.
