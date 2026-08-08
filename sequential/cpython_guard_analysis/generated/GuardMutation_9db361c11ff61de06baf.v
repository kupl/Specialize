From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_9db361c11ff61de06baf.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "9db361c11ff61de06bafb9a8d183120c19b633eed9bf5bc8fbfece6a9af6fd98".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_9db361c11ff61de06baf.

Print Assumptions GuardMutation_9db361c11ff61de06baf.guard_necessary.
