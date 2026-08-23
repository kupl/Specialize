From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_55c4e730828fae1f0bf5.
  Import CPythonSubscript.

  Definition mutation_identity : string := "55c4e730828fae1f0bf5cfe5d34c5723ebdf98227fc2d62bafa68f4997aa7b97".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: VList items true :: _ =>
        true && match items with _ :: _ => true | _ => false end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt _ _ :: VList (result :: _) true :: rest =>
          finish s rest (result) []
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (- compact_limit) true; VList [VOther 1] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KListInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_55c4e730828fae1f0bf5.

Print Assumptions GuardMutation_55c4e730828fae1f0bf5.guard_necessary.
