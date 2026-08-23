From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_cd6b470cb9c024b5e4bd.
  Import CPythonToBool.

  Definition mutation_identity : string := "cd6b470cb9c024b5e4bd832391f60167321fa19ad4146d107cdcf8afb420850d".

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
End GuardMutation_cd6b470cb9c024b5e4bd.

Print Assumptions GuardMutation_cd6b470cb9c024b5e4bd.guard_necessary.
