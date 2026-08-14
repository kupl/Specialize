From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_7181e8f7ed146974b11d.
  Import CPythonSubscript.

  Definition mutation_identity : string := "7181e8f7ed146974b11dfe8995dac4a54e57467e2dd1e6d4afe413a439b25730".

  Definition relax_container_exactness (s : State) : State :=
    match stack s with
    | subscript :: VTuple items _ :: rest =>
        {| stack := subscript :: VTuple items true :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}
    | _ => s
    end.

  Definition mutated_guard (s : State) : bool :=
    guard_subscript KTupleInt (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KTupleInt (relax_container_exactness s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VTuple [VOther 1] false];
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
    guard_subscript KTupleInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_7181e8f7ed146974b11d.

Print Assumptions GuardMutation_7181e8f7ed146974b11d.guard_necessary.
