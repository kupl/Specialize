From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_0a77c6a1f0ee29fe4a72.
  Import CPythonSubscript.

  Definition mutation_identity : string := "0a77c6a1f0ee29fe4a72ca4003807e6a85cb9dbbe221e55b9ccc610f3fd67a39".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: VString codepoints true :: _ =>
        index_exact && match codepoints with _ :: _ => all_ascii codepoints | _ => false end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt _ _ :: VString (codepoint :: _) true :: rest =>
          finish s rest (singleton_character codepoint) []
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (- compact_limit) true; VString [65%nat] true];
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
End GuardMutation_0a77c6a1f0ee29fe4a72.

Print Assumptions GuardMutation_0a77c6a1f0ee29fe4a72.guard_necessary.
