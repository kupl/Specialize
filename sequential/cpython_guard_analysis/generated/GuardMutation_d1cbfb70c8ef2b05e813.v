From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d1cbfb70c8ef2b05e813.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "d1cbfb70c8ef2b05e813310be01a341006168218fc964cec4d49ad7aaf1527af".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_d1cbfb70c8ef2b05e813.

Print Assumptions GuardMutation_d1cbfb70c8ef2b05e813.guard_necessary.
