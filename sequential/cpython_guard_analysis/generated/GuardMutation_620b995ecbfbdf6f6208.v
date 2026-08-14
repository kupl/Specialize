From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_620b995ecbfbdf6f6208.
  Import CPythonSubscript.

  Definition mutation_identity : string := "620b995ecbfbdf6f6208f9da6538fcd1b651f6264ab8f1b118fb865f48c34632".

  Definition relax_container_exactness (s : State) : State :=
    match stack s with
    | subscript :: VString codepoints _ :: rest =>
        {| stack := subscript :: VString codepoints true :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}
    | _ => s
    end.

  Definition mutated_guard (s : State) : bool :=
    guard_subscript KUnicodeInt (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KUnicodeInt (relax_container_exactness s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VString [65%nat] false];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun items _ =>
           match items with
           | result :: _ => HelperValue result []
           | _ => HelperException EHelperError []
           end |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KUnicodeInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_620b995ecbfbdf6f6208.

Print Assumptions GuardMutation_620b995ecbfbdf6f6208.guard_necessary.
