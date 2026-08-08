From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_c79c85dae6a014fb06f5.
  Import CPythonToBool.

  Definition mutation_identity : string := "c79c85dae6a014fb06f54dbebe9ea3f73179998116de419da7a269f78133e1c4".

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
End GuardMutation_c79c85dae6a014fb06f5.

Print Assumptions GuardMutation_c79c85dae6a014fb06f5.guard_necessary.
