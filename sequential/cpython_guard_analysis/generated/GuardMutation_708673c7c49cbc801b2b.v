From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_708673c7c49cbc801b2b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "708673c7c49cbc801b2b7d79612c21e4a596d56e911613731fcd39700acb9f1a".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_708673c7c49cbc801b2b.

Print Assumptions GuardMutation_708673c7c49cbc801b2b.guard_necessary.
