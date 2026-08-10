From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4a7c39249df734e4db38.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "4a7c39249df734e4db38480539dab783356aae1365a8ee08e109fa3afc19fe14".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_4a7c39249df734e4db38.

Print Assumptions GuardMutation_4a7c39249df734e4db38.guard_necessary.
