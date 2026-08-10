From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_efcf9bbc2dcf9ffefaa5.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "efcf9bbc2dcf9ffefaa557b8f0f768de4bb9895b52048fe245af11b24fab662d".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_efcf9bbc2dcf9ffefaa5.

Print Assumptions GuardMutation_efcf9bbc2dcf9ffefaa5.guard_necessary.
