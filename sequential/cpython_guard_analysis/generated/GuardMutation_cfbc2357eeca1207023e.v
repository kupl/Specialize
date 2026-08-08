From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_cfbc2357eeca1207023e.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "cfbc2357eeca1207023e185a2bfb56e75c3089bafcd677cb9b2392ffe91f7cc7".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_cfbc2357eeca1207023e.

Print Assumptions GuardMutation_cfbc2357eeca1207023e.guard_necessary.
