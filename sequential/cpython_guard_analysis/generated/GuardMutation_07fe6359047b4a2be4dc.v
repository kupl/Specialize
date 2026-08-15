From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_07fe6359047b4a2be4dc.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "07fe6359047b4a2be4dcc2b75afc2d11083079d123d8466f4b16a9882878ef11".

  Theorem guard_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. exact tuple_arity_guard_is_necessary. Qed.
End GuardMutation_07fe6359047b4a2be4dc.

Print Assumptions GuardMutation_07fe6359047b4a2be4dc.guard_necessary.
