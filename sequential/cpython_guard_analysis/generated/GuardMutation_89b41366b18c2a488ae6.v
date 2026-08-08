From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_89b41366b18c2a488ae6.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "89b41366b18c2a488ae6b1ba4c2111efc7ea8643b63f9b2f6249dff768a0fe88".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_89b41366b18c2a488ae6.

Print Assumptions GuardMutation_89b41366b18c2a488ae6.guard_necessary.
