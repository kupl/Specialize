From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cd5733618d8513a9906b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "cd5733618d8513a9906bab8226700540d76ee603b6632b4be1d07636fef8fa6e".

  Theorem guard_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. exact two_tuple_arity_guard_is_necessary. Qed.
End GuardMutation_cd5733618d8513a9906b.

Print Assumptions GuardMutation_cd5733618d8513a9906b.guard_necessary.
