From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_a4fe11cb6755e4293f03.
  Import CPythonSubscript.

  Definition mutation_identity : string := "a4fe11cb6755e4293f03cf14bf6638ce87e642015fbf4586534eac44eb944e8c".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt index true :: VList items true :: _ => is_compact_payload index && negb (Z.ltb index 0)
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | VInt index true :: VList items true :: rest =>
          match sequence_lookup items index with
          | Some result => finish s rest (result) []
          | None => raise_without_pop s EInternalInvariant []
          end
      | _ => raise_without_pop s EInternalInvariant []
      end
    else Deoptimized (deopt s).

  Definition witness_state : State :=
    {| stack := [VInt 0 true; VList [] true];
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
End GuardMutation_a4fe11cb6755e4293f03.

Print Assumptions GuardMutation_a4fe11cb6755e4293f03.guard_necessary.
