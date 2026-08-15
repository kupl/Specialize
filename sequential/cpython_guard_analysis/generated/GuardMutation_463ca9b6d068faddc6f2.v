From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_463ca9b6d068faddc6f2.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "463ca9b6d068faddc6f2cc61fe11a4f412d153a2d2e1acbd17af6ad1349f4732".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_463ca9b6d068faddc6f2.

Print Assumptions GuardMutation_463ca9b6d068faddc6f2.guard_necessary.
