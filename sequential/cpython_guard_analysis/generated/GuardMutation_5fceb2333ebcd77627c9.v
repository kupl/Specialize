From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_5fceb2333ebcd77627c9.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "5fceb2333ebcd77627c9933f2ce2ee7451a00dd89b766b7b30838807446ef0fd".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_5fceb2333ebcd77627c9.

Print Assumptions GuardMutation_5fceb2333ebcd77627c9.guard_necessary.
