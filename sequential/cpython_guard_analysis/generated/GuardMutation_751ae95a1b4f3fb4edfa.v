From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_send Require Import Send.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_751ae95a1b4f3fb4edfa.
  Import CPythonSend.

  Definition mutation_identity : string := "751ae95a1b4f3fb4edfa6a4a7a41c5508f563629edff6bf6a11ff126647a80fe".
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
End GuardMutation_751ae95a1b4f3fb4edfa.

Print Assumptions GuardMutation_751ae95a1b4f3fb4edfa.guard_necessary.
