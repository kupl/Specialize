From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_953931012d5ebf4fe09f.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "953931012d5ebf4fe09fe110c3963501273478d1b3954d4ad395a2fd2f6a8ab8".

  Theorem guard_necessary : consuming_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary_consuming. Qed.
End GuardMutation_953931012d5ebf4fe09f.

Print Assumptions GuardMutation_953931012d5ebf4fe09f.guard_necessary.
