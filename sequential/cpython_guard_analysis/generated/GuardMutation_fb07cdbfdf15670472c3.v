From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_fb07cdbfdf15670472c3.
  Import CPythonGetIter.

  Definition mutation_identity : string := "fb07cdbfdf15670472c332cc2a353b3cde74308d9b3f450028dcb56b927a0b7f".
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
End GuardMutation_fb07cdbfdf15670472c3.

Print Assumptions GuardMutation_fb07cdbfdf15670472c3.guard_necessary.
