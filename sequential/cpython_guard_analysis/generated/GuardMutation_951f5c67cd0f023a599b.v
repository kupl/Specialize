From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_951f5c67cd0f023a599b.
  Import CPythonSend.

  Definition mutation_identity : string := "951f5c67cd0f023a599bb2b28aa8fa464ef76b99e8b3ad86bca32daed5c7604b".
  Definition witness_state : State :=
    {| stack := [VPayload 9; VTaggedIndex 0; VVirtual 7 [11] None];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VNull :: _ :: _ => false
    | _ :: _ :: _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step SendVirtual s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_send SendVirtual witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_send witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_951f5c67cd0f023a599b.

Print Assumptions GuardMutation_951f5c67cd0f023a599b.guard_necessary.
