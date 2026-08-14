From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8fdca186fe617b4b2ec6.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "8fdca186fe617b4b2ec6418ad72e001c664e9d0a6e0b309bff02d3034af55736".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_8fdca186fe617b4b2ec6.

Print Assumptions GuardMutation_8fdca186fe617b4b2ec6.guard_necessary.
