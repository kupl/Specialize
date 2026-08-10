From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_2f2f5294746da4e10b62.
  Import CPythonSubscript.

  Definition mutation_identity : string := "2f2f5294746da4e10b6277cc4f58717a30bf6409528471281c5b9176e473a919".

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
End GuardMutation_2f2f5294746da4e10b62.

Print Assumptions GuardMutation_2f2f5294746da4e10b62.guard_necessary.
