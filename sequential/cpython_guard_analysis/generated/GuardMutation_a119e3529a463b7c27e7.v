From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a119e3529a463b7c27e7.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a119e3529a463b7c27e78f431cad790eac1271239672c7910cf436a3628fcda7".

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
    guard_subscript KUstrInt (relax_container_exactness s).

  Definition mutated_specialized (s : State) : Outcome :=
    specialized_subscript KUstrInt (relax_container_exactness s).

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
    guard_subscript KUstrInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a119e3529a463b7c27e7.

Print Assumptions GuardMutation_a119e3529a463b7c27e7.guard_necessary.
