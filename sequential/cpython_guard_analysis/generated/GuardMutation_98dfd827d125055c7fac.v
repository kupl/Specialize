From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_98dfd827d125055c7fac.
  Import CPythonSubscript.

  Definition mutation_identity : string := "98dfd827d125055c7fac2b573096d6f25267f9440ff4f0d39b753009c442b601".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VList items true :: _ =>
        is_compact_payload index &&
        match sequence_lookup items (Z.abs index) with
        | Some result => true
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VList items true :: rest =>
          match sequence_lookup items (Z.abs index) with
          | Some result => finish s rest (result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (-1) true; VList [VOther 1; VOther 2; VOther 3] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KListNonnegativeInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_98dfd827d125055c7fac.

Print Assumptions GuardMutation_98dfd827d125055c7fac.guard_necessary.
