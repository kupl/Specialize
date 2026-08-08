From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f0eb87a6541623dfea7e.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "f0eb87a6541623dfea7e43be27a3b831ad84db11c87474bee954dd259f85c68d".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_f0eb87a6541623dfea7e.

Print Assumptions GuardMutation_f0eb87a6541623dfea7e.guard_necessary.
