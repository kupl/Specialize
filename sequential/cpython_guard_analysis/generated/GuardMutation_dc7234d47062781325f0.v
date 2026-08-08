From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_dc7234d47062781325f0.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "dc7234d47062781325f0cf60f027fc666c4a7f38402132c9afd1624740b1cffd".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_dc7234d47062781325f0.

Print Assumptions GuardMutation_dc7234d47062781325f0.guard_necessary.
