From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_88fd8d33e70f0258e9ff.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "88fd8d33e70f0258e9fffff1f241c394a0291d65dbe6e709a77e892daaa82647".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_88fd8d33e70f0258e9ff.

Print Assumptions GuardMutation_88fd8d33e70f0258e9ff.guard_necessary.
