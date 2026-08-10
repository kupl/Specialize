From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dba5571da87fe790926f.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "dba5571da87fe790926f1f311147201fcac8baaf73e1497d551916abd7ada512".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_dba5571da87fe790926f.

Print Assumptions GuardMutation_dba5571da87fe790926f.guard_necessary.
