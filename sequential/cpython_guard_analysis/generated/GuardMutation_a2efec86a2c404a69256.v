From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a2efec86a2c404a69256.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a2efec86a2c404a69256b74036a157e2721f3653dec3ede04c3914589ad1fc2a".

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
End GuardMutation_a2efec86a2c404a69256.

Print Assumptions GuardMutation_a2efec86a2c404a69256.guard_necessary.
