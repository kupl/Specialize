From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_72776569a7af4489e766.
  Import CPythonSubscript.

  Definition mutation_identity : string := "72776569a7af4489e766b85d3bec09d47eefccec269b2991d6a79cdab0330f3c".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VString codepoints true :: _ =>
        is_compact_payload index &&
        match nth_error codepoints (Z.to_nat (Z.abs index)) with
        | Some result => Nat.leb result 127
        | None => false
        end
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VString codepoints true :: rest =>
          match nth_error codepoints (Z.to_nat (Z.abs index)) with
          | Some result => finish s rest (singleton_character result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt (-1) true; VString [65%nat; 66%nat; 67%nat] true];
       ip := 0; exc := None; events := [];
       dict_subscript_result :=
         fun _ _ => HelperException EKeyError [];
       list_slice_result :=
         fun _ _ => HelperException EHelperError [] |}.

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    guard_subscript KUstrInt witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_binary_subscr witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_72776569a7af4489e766.

Print Assumptions GuardMutation_72776569a7af4489e766.guard_necessary.
