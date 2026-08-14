From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_a0289f085850176eeb2a.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "a0289f085850176eeb2a157bc93113bf622e56f5d031086f2bf55d0e01dbb713".

  Theorem guard_necessary : direct_guard_necessary GuardCallableType.
  Proof. exact callable_type_guard_necessary. Qed.
End GuardMutation_a0289f085850176eeb2a.

Print Assumptions GuardMutation_a0289f085850176eeb2a.guard_necessary.
