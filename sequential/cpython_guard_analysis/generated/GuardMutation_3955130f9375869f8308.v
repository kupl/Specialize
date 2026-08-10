From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_3955130f9375869f8308.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "3955130f9375869f8308fda86a0e04c9ca0ce2a0486e87f490f06db8282dc16a".

  Theorem guard_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. exact list_arity_guard_is_necessary. Qed.
End GuardMutation_3955130f9375869f8308.

Print Assumptions GuardMutation_3955130f9375869f8308.guard_necessary.
