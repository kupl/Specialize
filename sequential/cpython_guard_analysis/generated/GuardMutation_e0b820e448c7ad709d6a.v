From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_e0b820e448c7ad709d6a.
  Import CPythonSubscript.

  Definition mutation_identity : string := "e0b820e448c7ad709d6a2e7ce0aa766b1ebd5543aa526a8952e16470f5c07a90".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VTuple items true :: _ =>
        is_compact_payload index &&
        match sequence_lookup items (Z.abs index) with
        | Some result => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VTuple items true :: rest =>
          match sequence_lookup items (Z.abs index) with
          | Some result => finish s rest (result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (-1) true; VTuple [VOther 1; VOther 2; VOther 3] true];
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
End GuardMutation_e0b820e448c7ad709d6a.

Print Assumptions GuardMutation_e0b820e448c7ad709d6a.guard_necessary.
