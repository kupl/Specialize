From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5d38d8b30776b3ac69e0.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "5d38d8b30776b3ac69e053875c3a7a59d946a0bc2b9dee08ce93a6ce74e0e3ba".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_5d38d8b30776b3ac69e0.

Print Assumptions GuardMutation_5d38d8b30776b3ac69e0.guard_necessary.
