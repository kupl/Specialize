From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d1f257e36c121c06134b.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "d1f257e36c121c06134b8d2b5046618b6302c24df0f3101cd886a05c2aca8eba".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_d1f257e36c121c06134b.

Print Assumptions GuardMutation_d1f257e36c121c06134b.guard_necessary.
