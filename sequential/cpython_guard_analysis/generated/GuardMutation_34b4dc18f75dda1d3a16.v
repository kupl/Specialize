From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_34b4dc18f75dda1d3a16.
  Import CPythonGetIter.

  Definition mutation_identity : string := "34b4dc18f75dda1d3a1687559a90ee38d465dd9f4ca74f1f18c8d474eeba9a9c".
  Definition witness_state : State :=
    {| stack := [VIterable 7 false true];
       ip := 4; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VIterable _ _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VIterable tag has_virtual self_iter :: rest =>
          finish s rest (VIterable tag has_virtual self_iter) (VTaggedIndex 0)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_get_iter IterVirtual witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_get_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_34b4dc18f75dda1d3a16.

Print Assumptions GuardMutation_34b4dc18f75dda1d3a16.guard_necessary.
