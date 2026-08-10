From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_aeffa1ac99fb84e834a1.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "aeffa1ac99fb84e834a111bcc90a77dc79926ffa329c6b83cef164372763ebaa".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_aeffa1ac99fb84e834a1.

Print Assumptions GuardMutation_aeffa1ac99fb84e834a1.guard_necessary.
