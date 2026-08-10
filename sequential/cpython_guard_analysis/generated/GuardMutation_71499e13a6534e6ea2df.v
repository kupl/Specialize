From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_71499e13a6534e6ea2df.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "71499e13a6534e6ea2df7a9fa4dbcd96b94669f8689202617786c8764eb9e16b".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_71499e13a6534e6ea2df.

Print Assumptions GuardMutation_71499e13a6534e6ea2df.guard_necessary.
