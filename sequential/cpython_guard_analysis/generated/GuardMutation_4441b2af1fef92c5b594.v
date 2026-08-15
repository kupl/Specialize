From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_4441b2af1fef92c5b594.
  Import CPythonGetIter.

  Definition mutation_identity : string := "4441b2af1fef92c5b59468d72e078519fadfd14511dfdff4570e34178b419090".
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
End GuardMutation_4441b2af1fef92c5b594.

Print Assumptions GuardMutation_4441b2af1fef92c5b594.guard_necessary.
