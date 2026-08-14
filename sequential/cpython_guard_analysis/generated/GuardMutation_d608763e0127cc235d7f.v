From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_d608763e0127cc235d7f.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "d608763e0127cc235d7ffb6922b6c89556c74a4c836cf16a717bef3ea1fa2c00".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_d608763e0127cc235d7f.

Print Assumptions GuardMutation_d608763e0127cc235d7f.guard_necessary.
