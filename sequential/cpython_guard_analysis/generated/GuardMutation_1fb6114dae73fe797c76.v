From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_1fb6114dae73fe797c76.
  Import CPythonSubscript.

  Definition mutation_identity : string := "1fb6114dae73fe797c76423cc751db864e4dd08a0be235929017654e20c9ffcf".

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
End GuardMutation_1fb6114dae73fe797c76.

Print Assumptions GuardMutation_1fb6114dae73fe797c76.guard_necessary.
