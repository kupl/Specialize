From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_87e5b035a615db9a31ab.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "87e5b035a615db9a31abc55e91e318434e2434b803277394960b39f0fb006503".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_87e5b035a615db9a31ab.

Print Assumptions GuardMutation_87e5b035a615db9a31ab.guard_necessary.
