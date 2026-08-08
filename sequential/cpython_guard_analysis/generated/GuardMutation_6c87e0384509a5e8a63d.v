From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_6c87e0384509a5e8a63d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "6c87e0384509a5e8a63dd475aa014772356c49e46c02f65705d5759ae0a0bfcc".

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
End GuardMutation_6c87e0384509a5e8a63d.

Print Assumptions GuardMutation_6c87e0384509a5e8a63d.guard_necessary.
