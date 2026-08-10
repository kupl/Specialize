From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c0951b5e2e55dd0d31ad.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "c0951b5e2e55dd0d31adf7c094f8eed91f09bb23b4c1b596edd4ac9a9bf169b9".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_c0951b5e2e55dd0d31ad.

Print Assumptions GuardMutation_c0951b5e2e55dd0d31ad.guard_necessary.
