From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_c17cef46039bf0a83c68.
  Import CPythonToBool.

  Definition mutation_identity : string := "c17cef46039bf0a83c68a67fc10c52846af72d3be787231066a320034496a0df".

  Definition witness : State :=
    {| stack := [VStringSubclass [1%nat] (Some false)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_fast_value_including_subclasses KString item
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
    guard_to_bool KString witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_c17cef46039bf0a83c68.

Print Assumptions GuardMutation_c17cef46039bf0a83c68.guard_necessary.
