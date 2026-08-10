From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_39a1dbfc794398b3616a.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "39a1dbfc794398b3616a0d228ffe5622e1362079a58d90d4aab54c3b9c6915b2".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_39a1dbfc794398b3616a.

Print Assumptions GuardMutation_39a1dbfc794398b3616a.guard_necessary.
