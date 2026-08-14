From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_80dee5b5ed7506438938.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "80dee5b5ed7506438938d2727eab5f81212b75c6df46f4dc06ba15187a81bd44".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_80dee5b5ed7506438938.

Print Assumptions GuardMutation_80dee5b5ed7506438938.guard_necessary.
