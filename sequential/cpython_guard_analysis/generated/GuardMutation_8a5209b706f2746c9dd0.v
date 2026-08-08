From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_8a5209b706f2746c9dd0.
  Import CPythonSend.

  Definition mutation_identity : string := "8a5209b706f2746c9dd0f86bdbc7e54aa92c7aff8d1aa886e31d2d0ed45fb954".
  Definition witness_state : State :=
    {| stack := [VNone; VNull;
                    VGenerator 7 false (BehaviorYield 11) false];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: _ :: VGenerator _ _ _ _ :: _ => negb (pep523_hooked s)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step SendGen s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_send SendGen witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_send witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_8a5209b706f2746c9dd0.

Print Assumptions GuardMutation_8a5209b706f2746c9dd0.guard_necessary.
