From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_589244891cb55980c9f9.
  Import CPythonSend.

  Definition mutation_identity : string := "589244891cb55980c9f99d88ac5fdf75b8ed0a149cc29f05c7f6b96755c55e5e".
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
End GuardMutation_589244891cb55980c9f9.

Print Assumptions GuardMutation_589244891cb55980c9f9.guard_necessary.
