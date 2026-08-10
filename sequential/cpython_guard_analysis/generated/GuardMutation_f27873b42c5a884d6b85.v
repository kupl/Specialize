From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_f27873b42c5a884d6b85.
  Import CPythonSubscript.

  Definition mutation_identity : string := "f27873b42c5a884d6b85a75a61ae3ed06957465a5db734146c06105e8fb70e83".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | VInt _ index_exact :: VList items true :: _ =>
        index_exact && match items with _ :: _ => true | _ => false end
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
End GuardMutation_f27873b42c5a884d6b85.

Print Assumptions GuardMutation_f27873b42c5a884d6b85.guard_necessary.
