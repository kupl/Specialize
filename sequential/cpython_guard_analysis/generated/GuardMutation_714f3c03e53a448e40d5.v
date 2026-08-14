From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_714f3c03e53a448e40d5.
  Import CPythonForIter.

  Definition mutation_identity : string := "714f3c03e53a448e40d5595f7a3754943ee3ff2467997ba1946dc8551ef62c66".
  Definition witness_state : State :=
    {| stack := [VNull; VGenerator 7 [11] true];
       ip := 4; exc := None; oparg := 2; pep523_hooked := true |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VGenerator _ _ ready :: _ => ready
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then fast_step IterGen s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_for_iter IterGen witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_714f3c03e53a448e40d5.

Print Assumptions GuardMutation_714f3c03e53a448e40d5.guard_necessary.
