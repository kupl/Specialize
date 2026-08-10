From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_6dcb2ea9c8bac47a6b4b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "6dcb2ea9c8bac47a6b4be4d9086d441c0007fc19c5d20b7f358496f849ffa4ed".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_6dcb2ea9c8bac47a6b4b.

Print Assumptions GuardMutation_6dcb2ea9c8bac47a6b4b.guard_necessary.
