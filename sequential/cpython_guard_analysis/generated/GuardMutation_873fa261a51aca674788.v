From Stdlib Require Import List String.
From CRIS.cpython_unpack_tuple Require Import UnpackSequenceTuple.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_873fa261a51aca674788.
  Import CPythonUnpackTuple.

  Definition mutation_identity : string := "873fa261a51aca6747888f35efe7be13d93649940d7d60b41d8991ff179d902d".

  Theorem guard_necessary :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. exact weakened_two_tuple_guard_is_unsound. Qed.
End GuardMutation_873fa261a51aca674788.

Print Assumptions GuardMutation_873fa261a51aca674788.guard_necessary.
