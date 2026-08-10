From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_7d0fb24e320f73bfa059.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "7d0fb24e320f73bfa05904354ca47f35238e2e7e97ccba731711354c1997c741".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_7d0fb24e320f73bfa059.

Print Assumptions GuardMutation_7d0fb24e320f73bfa059.guard_necessary.
