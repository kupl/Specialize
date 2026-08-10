From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_72dae7c9532eae86a9d8.
  Import CPythonForIter.

  Definition mutation_identity : string := "72dae7c9532eae86a9d8af1113fdce4733e09104c3f46274c288428fd3a32c9e".
  Definition witness_state : State :=
    {| stack := [VNull; VTupleSubclass 7 [11]];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}.

  (** The relaxed type check accepts the layout-compatible subtype, but its
      ordinary self-iterator producer supplies NULL rather than the tagged
      index required by the exact-builtin fast path. *)
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VTupleSubclass _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then fast_step IterTuple s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_for_iter IterTuple witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_72dae7c9532eae86a9d8.

Print Assumptions GuardMutation_72dae7c9532eae86a9d8.guard_necessary.
