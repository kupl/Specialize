From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_378b407fe8d5d076b199.
  Import CPythonSubscript.

  Definition mutation_identity : string := "378b407fe8d5d076b1996ba179f4b6daf49f3af1b620e41a251543c897d7f6e5".

  Definition relax_container_exactness (s : State) : State :=
    match stack s with
    | subscript :: VList items _ :: rest =>
        {| stack := subscript :: VList items true :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}
    | _ => s
    end.

  Definition mutated_guard (s : State) : bool :=
    guard_subscript KListInt (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KListInt (relax_container_exactness s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VList [VOther 1] false];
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
    guard_subscript KListInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_378b407fe8d5d076b199.

Print Assumptions GuardMutation_378b407fe8d5d076b199.guard_necessary.
