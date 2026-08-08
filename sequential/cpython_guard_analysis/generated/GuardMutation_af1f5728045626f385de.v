From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_af1f5728045626f385de.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "af1f5728045626f385deb5bfdcd141fa4f960bb9e4c75744d2a7cfd6d4a272a2".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_af1f5728045626f385de.

Print Assumptions GuardMutation_af1f5728045626f385de.guard_necessary.
