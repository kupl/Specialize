From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_ace0d2db032506d975ad.
  Import CPythonSubscript.

  Definition mutation_identity : string := "ace0d2db032506d975ad4b94d6476b6a771dc98cd2d257a1218fc4517d9c2e42".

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
End GuardMutation_ace0d2db032506d975ad.

Print Assumptions GuardMutation_ace0d2db032506d975ad.guard_necessary.
