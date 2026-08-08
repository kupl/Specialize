From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_c841d8975d28a2a79ba5.
  Import CPythonSubscript.

  Definition mutation_identity : string := "c841d8975d28a2a79ba52ee05a70da7204929042a39eed309bc132b7dc02a725".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VTuple items true :: _ => is_compact_payload index && negb (Z.ltb index 0)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VTuple items true :: rest =>
          match sequence_lookup items index with
          | Some result => finish s rest (result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VTuple [] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KTupleInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_c841d8975d28a2a79ba5.

Print Assumptions GuardMutation_c841d8975d28a2a79ba5.guard_necessary.
