From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_0cedc6fa7dd8c927b9d4.
  Import CPythonSend.

  Definition mutation_identity : string := "0cedc6fa7dd8c927b9d4991935f55e773c15f15418124b5136013c8551aae1b2".
  Definition witness_state : State :=
    {| stack := [VNone; VNull; VVirtual 7 [11] None];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VNone :: _ :: _ :: _ => true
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
End GuardMutation_0cedc6fa7dd8c927b9d4.

Print Assumptions GuardMutation_0cedc6fa7dd8c927b9d4.guard_necessary.
