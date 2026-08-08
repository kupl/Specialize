From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_523c6ffee18b9b970e48.
  Import CPythonSubscript.

  Definition mutation_identity : string := "523c6ffee18b9b970e480022ecafb8d9dd8a9f2ba26add68da95c28b9483f4ce".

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
End GuardMutation_523c6ffee18b9b970e48.

Print Assumptions GuardMutation_523c6ffee18b9b970e48.guard_necessary.
