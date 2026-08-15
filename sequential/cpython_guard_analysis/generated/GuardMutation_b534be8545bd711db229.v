From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_b534be8545bd711db229.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "b534be8545bd711db2291de5ed8c2f7c26fa83da8b2213c2546cc09b95e68c7c".

  Theorem guard_necessary :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. exact weakened_list_guard_is_unsound. Qed.
End GuardMutation_b534be8545bd711db229.

Print Assumptions GuardMutation_b534be8545bd711db229.guard_necessary.
