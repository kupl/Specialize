From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_b48e8b443a56419f46f7.
  Import CPythonSubscript.

  Definition mutation_identity : string := "b48e8b443a56419f46f7d626d2ea9a84231f5ded1329b05a73bf57a13676ce7d".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | _ :: VList _ true :: _ => true
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then raise_without_pop s EInternalInvariant []
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VOther 0; VList [] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [ESliceHelper] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KListSlice witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_b48e8b443a56419f46f7.

Print Assumptions GuardMutation_b48e8b443a56419f46f7.guard_necessary.
