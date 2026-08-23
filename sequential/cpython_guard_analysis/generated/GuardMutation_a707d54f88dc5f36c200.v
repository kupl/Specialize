From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a707d54f88dc5f36c200.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "a707d54f88dc5f36c2006017dba17eefcc33b7748ed1dc9a5bcab9c29426c21c".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_a707d54f88dc5f36c200.

Print Assumptions GuardMutation_a707d54f88dc5f36c200.guard_necessary.
