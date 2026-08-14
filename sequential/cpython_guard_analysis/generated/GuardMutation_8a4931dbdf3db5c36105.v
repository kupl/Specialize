From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_8a4931dbdf3db5c36105.
  Import CPythonSubscript.

  Definition mutation_identity : string := "8a4931dbdf3db5c361052db72ed77508eff887cfecd5b9afa6072081480b41c3".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ =>
        is_compact_payload index && negb (Z.ltb index 0) &&
        match nth_error codepoints (Z.to_nat index) with
        | Some _ => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match nth_error codepoints (Z.to_nat index) with
          | Some codepoint =>
              if Nat.leb codepoint 127
              then finish s rest (singleton_character codepoint) []
              else raise_without_pop s EInternalInvariant []
          | None => raise_without_pop s EInternalInvariant []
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
    guard_subscript KUstrInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_8a4931dbdf3db5c36105.

Print Assumptions GuardMutation_8a4931dbdf3db5c36105.guard_necessary.
