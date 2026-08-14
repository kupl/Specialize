From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_c153008839ecf455c73f.
  Import CPythonForIter.

  Definition mutation_identity : string := "c153008839ecf455c73fc7afc807b592ebd89c0784ec16ae634456eeaa79cafc".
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
End GuardMutation_c153008839ecf455c73f.

Print Assumptions GuardMutation_c153008839ecf455c73f.guard_necessary.
