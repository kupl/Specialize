From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_93905c59892d313e555c.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "93905c59892d313e555c64f688f0668a56f2a29fbef894da637046ef25e118d2".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_93905c59892d313e555c.

Print Assumptions GuardMutation_93905c59892d313e555c.guard_necessary.
