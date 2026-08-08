From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_ef1337d58b7ec49936fc.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "ef1337d58b7ec49936fcb8150992f617eaf61ea1b2d2b4864e5805554e1ea0d8".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_ef1337d58b7ec49936fc.

Print Assumptions GuardMutation_ef1337d58b7ec49936fc.guard_necessary.
