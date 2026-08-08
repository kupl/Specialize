From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_48a1c7dbc2a4e3bab81f.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "48a1c7dbc2a4e3bab81fff1c73bb5188a515b73951a2a95725ba4ba8543a4a5a".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_48a1c7dbc2a4e3bab81f.

Print Assumptions GuardMutation_48a1c7dbc2a4e3bab81f.guard_necessary.
