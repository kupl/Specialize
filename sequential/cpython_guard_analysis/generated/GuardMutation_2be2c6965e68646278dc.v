From Stdlib Require Import List String Bool ZArith.
From CRIS.cpython_subscr Require Import Subscript.

Import ListNotations.
Open Scope string_scope.
Open Scope Z_scope.

Module GuardMutation_2be2c6965e68646278dc.
  Import CPythonSubscript.

  Definition mutation_identity : string := "2be2c6965e68646278dc636f621617b0392efbd5641ccde07f317d7aaabee02a".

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
End GuardMutation_2be2c6965e68646278dc.

Print Assumptions GuardMutation_2be2c6965e68646278dc.guard_necessary.
