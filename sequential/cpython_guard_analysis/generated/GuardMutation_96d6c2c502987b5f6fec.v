From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_96d6c2c502987b5f6fec.
  Import CPythonForIter.

  Definition mutation_identity : string := "96d6c2c502987b5f6fecc999941aeac6a842a4850fe18661f2772959d9d95ae1".
  Definition witness_state : State :=
    {| stack := [VNull; VListSubclass 7 [11]];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}.

  (** The relaxed type check accepts the layout-compatible subtype, but its
      ordinary self-iterator producer supplies NULL rather than the tagged
      index required by the exact-builtin fast path. *)
  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VListSubclass _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then fast_step IterList s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_for_iter IterList witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_96d6c2c502987b5f6fec.

Print Assumptions GuardMutation_96d6c2c502987b5f6fec.guard_necessary.
