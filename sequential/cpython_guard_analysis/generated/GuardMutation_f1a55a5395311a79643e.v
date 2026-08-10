From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f1a55a5395311a79643e.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "f1a55a5395311a79643ecde7dc79160d719dd9456b016fea3cb966d4a75e1ff1".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_f1a55a5395311a79643e.

Print Assumptions GuardMutation_f1a55a5395311a79643e.guard_necessary.
