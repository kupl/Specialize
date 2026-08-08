From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_cd4d4162a7a754354b3c.
  Import CPythonSubscript.

  Definition mutation_identity : string := "cd4d4162a7a754354b3c31cf15193b3795d1675cb8c1e742ed1f52d0e4015435".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: VTuple items true :: _ =>
        true && match items with _ :: _ => true | _ => false end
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
End GuardMutation_cd4d4162a7a754354b3c.

Print Assumptions GuardMutation_cd4d4162a7a754354b3c.guard_necessary.
