From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a2677b9c757300eeb6f2.
  Import CPythonSend.

  Definition mutation_identity : string := "a2677b9c757300eeb6f2a692932a9d6550f9e4251768bdaf39825cbedfb2c8bc".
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
End GuardMutation_a2677b9c757300eeb6f2.

Print Assumptions GuardMutation_a2677b9c757300eeb6f2.guard_necessary.
