From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_63462304fd547cb9bafd.
  Import CPythonSubscript.

  Definition mutation_identity : string := "63462304fd547cb9bafda8067259a98a8d080c72620b0939f7bb0174cdbfcc7a".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: VTuple items true :: _ =>
        index_exact && match items with _ :: _ => true | _ => false end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt _ _ :: VTuple (result :: _) true :: rest =>
          finish s rest (result) []
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (- compact_limit) true; VTuple [VOther 1] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KTupleInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_63462304fd547cb9bafd.

Print Assumptions GuardMutation_63462304fd547cb9bafd.guard_necessary.
