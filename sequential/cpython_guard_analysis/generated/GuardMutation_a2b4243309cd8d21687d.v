From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_a2b4243309cd8d21687d.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "a2b4243309cd8d21687d5ded9526ab48fdb00780d99e1153488ba3edc0a7dc0b".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_a2b4243309cd8d21687d.

Print Assumptions GuardMutation_a2b4243309cd8d21687d.guard_necessary.
