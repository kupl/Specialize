From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_74888e0467425a007f83.
  Import CPythonSend.

  Definition mutation_identity : string := "74888e0467425a007f83fd269532e49a41a5d64df8d2940bdbf41d9c9daa7ce6".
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
End GuardMutation_74888e0467425a007f83.

Print Assumptions GuardMutation_74888e0467425a007f83.guard_necessary.
