From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_bd2289f2d19a0d03d4ed.
  Import CPythonSubscript.

  Definition mutation_identity : string := "bd2289f2d19a0d03d4edd1748406ac0e579c47b8ed827487ee024355f076fa22".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VOther _ :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raise_without_pop s EInternalInvariant []
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 1; VOther 77];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperValue (VOther 1) [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KDict witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_bd2289f2d19a0d03d4ed.

Print Assumptions GuardMutation_bd2289f2d19a0d03d4ed.guard_necessary.
