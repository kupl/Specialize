From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a804d8803b66133e6bdc.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a804d8803b66133e6bdc56a5b9d0b35c43ea8b3a70f8e2d9722f6795ad1c659e".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VDict _ _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | subscript :: VDict dict_id _ :: rest =>
          apply_helper s rest (dict_subscript_result s dict_id subscript)
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 1; VDict 7 false];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperValue (VOther 1) [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KDict witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a804d8803b66133e6bdc.

Print Assumptions GuardMutation_a804d8803b66133e6bdc.guard_necessary.
