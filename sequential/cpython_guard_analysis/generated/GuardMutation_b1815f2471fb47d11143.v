From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b1815f2471fb47d11143.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "b1815f2471fb47d11143e63fcf1de17f512f43bf06f9333820361b7f52b6a8ef".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_b1815f2471fb47d11143.

Print Assumptions GuardMutation_b1815f2471fb47d11143.guard_necessary.
