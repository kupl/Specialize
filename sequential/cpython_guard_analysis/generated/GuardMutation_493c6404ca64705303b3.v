From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_493c6404ca64705303b3.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "493c6404ca64705303b3ed6964d304ff6fe0c8d8b6a2160b94e9d7b3eaef4fd4".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_493c6404ca64705303b3.

Print Assumptions GuardMutation_493c6404ca64705303b3.guard_necessary.
