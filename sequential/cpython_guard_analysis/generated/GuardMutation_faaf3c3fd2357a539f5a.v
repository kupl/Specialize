From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_faaf3c3fd2357a539f5a.
  Import CPythonSubscript.

  Definition mutation_identity : string := "faaf3c3fd2357a539f5a7b9fd9aa6a66ebf227ae833e257df885f433ea226dfd".

  Definition relax_container_exactness (s : State) : State :=
    match stack s with
    | subscript :: VDict dict_id _ :: rest =>
        {| stack := subscript :: VDict dict_id true :: rest;
           ip := ip s; exc := exc s; events := events s;
           dict_subscript_result := dict_subscript_result s;
           list_slice_result := list_slice_result s |}
    | _ => s
    end.

  Definition mutated_guard (s : State) : bool :=
    guard_subscript KExactDict (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KExactDict (relax_container_exactness s).

  Definition witness_state : State :=
    {| stack := [VOther 1; VDict 7 false];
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
    guard_subscript KExactDict witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_faaf3c3fd2357a539f5a.

Print Assumptions GuardMutation_faaf3c3fd2357a539f5a.guard_necessary.
