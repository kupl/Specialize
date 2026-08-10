From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_290b5bc505d761d84b75.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "290b5bc505d761d84b75efe6af0ecbd66109b3d3bdb1abefbe21ef81e541b1be".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_290b5bc505d761d84b75.

Print Assumptions GuardMutation_290b5bc505d761d84b75.guard_necessary.
