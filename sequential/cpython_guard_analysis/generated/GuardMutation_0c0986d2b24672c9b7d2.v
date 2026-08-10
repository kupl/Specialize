From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_0c0986d2b24672c9b7d2.
  Import CPythonForIter.

  Definition mutation_identity : string := "0c0986d2b24672c9b7d23cf3fd40406afe2b012da3a31eec2bb7bfaf31bf3bee".
  Definition witness_state : State :=
    {| stack := [VNull; VGenerator 7 [11] false];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VGenerator _ _ _ :: _ => negb (pep523_hooked s)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VNull :: VGenerator tag items _ :: rest =>
          generator_step s rest tag items true
      | _ => raised s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_for_iter IterGen witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_0c0986d2b24672c9b7d2.

Print Assumptions GuardMutation_0c0986d2b24672c9b7d2.guard_necessary.
