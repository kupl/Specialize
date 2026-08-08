From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_aefcffcab9d62a7a29c9.
  Import CPythonSubscript.

  Definition mutation_identity : string := "aefcffcab9d62a7a29c914a4bb5410d41d4bf71f5b0d04ba201f4f2757b9185e".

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
End GuardMutation_aefcffcab9d62a7a29c9.

Print Assumptions GuardMutation_aefcffcab9d62a7a29c9.guard_necessary.
