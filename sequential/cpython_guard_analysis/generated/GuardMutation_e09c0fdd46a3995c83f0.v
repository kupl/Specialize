From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_e09c0fdd46a3995c83f0.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "e09c0fdd46a3995c83f0cd928348fc2274c1cbff4256dbba9ef4d65bb9d01ce6".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_e09c0fdd46a3995c83f0.

Print Assumptions GuardMutation_e09c0fdd46a3995c83f0.guard_necessary.
