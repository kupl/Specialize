From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_f70c6d1a0e8abe8ce822.
  Import CPythonGetIter.

  Definition mutation_identity : string := "f70c6d1a0e8abe8ce822b8fc05cf1ae8b9c72a030661d27d214c90c3b72811cd".
  Definition witness_state : State :=
    {| stack := [VIterable 7 false false];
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
          finish s rest (VIterable tag has_virtual self_iter) VNull
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_get_iter IterSelf witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_get_iter witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_f70c6d1a0e8abe8ce822.

Print Assumptions GuardMutation_f70c6d1a0e8abe8ce822.guard_necessary.
