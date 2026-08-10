From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_9c4006d3d99ea8a04a13.
  Import CPythonSubscript.

  Definition mutation_identity : string := "9c4006d3d99ea8a04a13e640f2d131ba287865f0c81a3ff240f92db198bfe7f8".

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
    guard_subscript KListSlice (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KListSlice (relax_container_exactness s).

  Definition witness_state : State :=
    {| stack := [VSlice 0; VList [VOther 1] false];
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
    guard_subscript KListSlice witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_9c4006d3d99ea8a04a13.

Print Assumptions GuardMutation_9c4006d3d99ea8a04a13.guard_necessary.
