From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_1f91ae7957c622ef62a0.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "1f91ae7957c622ef62a0ac5c013f38903e6d91346fa26e5e4930907e46d3bdfd".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_1f91ae7957c622ef62a0.

Print Assumptions GuardMutation_1f91ae7957c622ef62a0.guard_necessary.
