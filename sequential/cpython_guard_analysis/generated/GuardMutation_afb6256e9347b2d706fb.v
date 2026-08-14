From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_for_iter Require Import ForIter.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_afb6256e9347b2d706fb.
  Import CPythonForIter.

  Definition mutation_identity : string := "afb6256e9347b2d706fb71203b8a89062b29fcd1da05649ceec14325eda1eaae".
  Definition witness_state : State :=
    {| stack := [VNull; VVirtual 7 [11] None];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}.

  Definition mutated_guard (_ : State) : bool := true.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then fast_step IterVirtual s
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_for_iter IterVirtual witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_for_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_afb6256e9347b2d706fb.

Print Assumptions GuardMutation_afb6256e9347b2d706fb.guard_necessary.
