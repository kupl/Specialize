From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9dd572170362c649d69e.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "9dd572170362c649d69ed638d3838250f5393933bceba55c3146cc8bf6942580".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_9dd572170362c649d69e.

Print Assumptions GuardMutation_9dd572170362c649d69e.guard_necessary.
