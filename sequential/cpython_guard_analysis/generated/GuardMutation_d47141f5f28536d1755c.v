From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_d47141f5f28536d1755c.
  Import CPythonToBool.

  Definition mutation_identity : string := "d47141f5f28536d1755c291859cb34266f1f851d2a0ef23fcba4b72a74e04245".

  Definition witness : State :=
    {| stack := [VIntSubclass 1 false (Some false)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => is_int_including_unbounded_subclasses item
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
    guard_to_bool KIntExact witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_d47141f5f28536d1755c.

Print Assumptions GuardMutation_d47141f5f28536d1755c.guard_necessary.
