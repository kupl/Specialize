From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_224f5981208b78e9b5e0.
  Import CPythonSubscript.

  Definition mutation_identity : string := "224f5981208b78e9b5e0fe4cd1d18e4a401dffaf6783c17db8c06dec542cf444".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ => is_compact_payload index && negb (Z.ltb index 0) && all_ascii codepoints
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match sequence_lookup (map singleton_character codepoints) index with
          | Some result => finish s rest (result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VString [] true];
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
End GuardMutation_224f5981208b78e9b5e0.

Print Assumptions GuardMutation_224f5981208b78e9b5e0.guard_necessary.
