From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c78b74f57778a4a430c5.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "c78b74f57778a4a430c5024edb0bc21b5d8d0672cdec386bfe3432914728fa56".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_c78b74f57778a4a430c5.

Print Assumptions GuardMutation_c78b74f57778a4a430c5.guard_necessary.
