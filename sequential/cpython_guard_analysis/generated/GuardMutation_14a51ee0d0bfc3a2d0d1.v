From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_14a51ee0d0bfc3a2d0d1.
  Import CPythonSubscript.

  Definition mutation_identity : string := "14a51ee0d0bfc3a2d0d1b5e0f7df82d3c372a9bf9a4f6daa70f7b6679124a0fe".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ =>
        is_compact_payload index && negb (Z.ltb index 0) &&
        match sequence_lookup (map singleton_character codepoints) index with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match sequence_lookup
            (map singleton_character codepoints) index with
          | Some (VString [codepoint] true) =>
              if Nat.ltb codepoint 128
              then finish s rest (singleton_character codepoint) []
              else raise_without_pop s EInternalInvariant []
          | _ => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VString [233%nat] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KStrInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_14a51ee0d0bfc3a2d0d1.

Print Assumptions GuardMutation_14a51ee0d0bfc3a2d0d1.guard_necessary.
