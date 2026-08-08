From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_24b309ce9e07b3a3e08c.
  Import CPythonToBool.

  Definition mutation_identity : string := "24b309ce9e07b3a3e08c821fb63252a9ff4abc51d13624009a69a36fb939e92b".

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
    guard_to_bool KInt witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_24b309ce9e07b3a3e08c.

Print Assumptions GuardMutation_24b309ce9e07b3a3e08c.guard_necessary.
