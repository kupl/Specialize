From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_de7506e20f817f24efe9.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "de7506e20f817f24efe95f7552638b1faf5bfdbee6bc1dd58dc505f37b7bdbbc".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_de7506e20f817f24efe9.

Print Assumptions GuardMutation_de7506e20f817f24efe9.guard_necessary.
