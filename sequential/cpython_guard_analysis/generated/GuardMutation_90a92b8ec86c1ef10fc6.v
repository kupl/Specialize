From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_90a92b8ec86c1ef10fc6.
  Import CPythonSend.

  Definition mutation_identity : string := "90a92b8ec86c1ef10fc6cdc935f5ff9512cf1ba62f95b959e0bf4618a90b29ae".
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
End GuardMutation_90a92b8ec86c1ef10fc6.

Print Assumptions GuardMutation_90a92b8ec86c1ef10fc6.guard_necessary.
