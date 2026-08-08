From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallAllocInit.

Open Scope string_scope.

Module GuardMutation_8af0a25e70880ed1a1de.
  Import CPythonCallAllocInit.

  Definition mutation_identity : string := "8af0a25e70880ed1a1dec49cf1d3aa7ad0762d559e325a319aa5c4ccfcc65215".

  Theorem guard_necessary : direct_guard_necessary GuardPep523.
  Proof. exact pep523_guard_necessary. Qed.
End GuardMutation_8af0a25e70880ed1a1de.

Print Assumptions GuardMutation_8af0a25e70880ed1a1de.guard_necessary.
