From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_to_bool Require Import ToBool.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_e5c11af038155f2c80a2.
  Import CPythonToBool.

  Definition mutation_identity : string := "e5c11af038155f2c80a25fce5b4145e4715c98490923e3980d02285525ab7f83".

  Definition witness : State :=
    {| stack := [VCustom (Some true)]; ip := 7%nat; exc := None |}.

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | item :: _ => true
    | [] => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | item :: rest => Normal
          {| stack := item :: rest;
             ip := S (ip s);
             exc := None |}
      | [] => raise_without_pop s EInternalInvariant
      end
    else Deoptimized s.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_to_bool KBool witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_to_bool witness).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_e5c11af038155f2c80a2.

Print Assumptions GuardMutation_e5c11af038155f2c80a2.guard_necessary.
