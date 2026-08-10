From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_12742827c65412d26f08.
  Import CPythonToBool.

  Definition mutation_identity : string := "12742827c65412d26f088f1dfb456fe5996744c263b7742d89b17cdf42c5b997".

  Definition witness : State :=
    {| stack := [VListSubclass 1 (Some false)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_fast_value_including_subclasses KList item
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => finish s rest (trusted_truth_fast (erase_truth_override item))
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_to_bool KList witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_12742827c65412d26f08.

Print Assumptions GuardMutation_12742827c65412d26f08.guard_necessary.
