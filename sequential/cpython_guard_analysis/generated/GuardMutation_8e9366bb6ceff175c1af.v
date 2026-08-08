From Stdlib Require Import List String Bool.
From CRIS.cpython_get_iter Require Import GetIter.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8e9366bb6ceff175c1af.
  Import CPythonGetIter.

  Definition mutation_identity : string := "8e9366bb6ceff175c1afe870a34fa381c23de20f97912bb423f2170d5fc37d08".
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
End GuardMutation_8e9366bb6ceff175c1af.

Print Assumptions GuardMutation_8e9366bb6ceff175c1af.guard_necessary.
