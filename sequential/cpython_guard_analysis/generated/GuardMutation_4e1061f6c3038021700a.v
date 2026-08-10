From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_4e1061f6c3038021700a.
  Import CPythonToBool.

  Definition mutation_identity : string := "4e1061f6c3038021700a0d3d72703071cfbbf2bf616ae4507855407725a15002".

  Definition witness : State :=
    {| stack := [VIntSubclass 1 true (Some false)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_fast_value_including_subclasses KInt item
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
    guard_to_bool KInt witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_4e1061f6c3038021700a.

Print Assumptions GuardMutation_4e1061f6c3038021700a.guard_necessary.
