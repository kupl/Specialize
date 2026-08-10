From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_15431322b5b216f4f078.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "15431322b5b216f4f078eebdd39943ebbcd3f6d9138f323b0f19045c37a25476".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_15431322b5b216f4f078.

Print Assumptions GuardMutation_15431322b5b216f4f078.guard_necessary.
