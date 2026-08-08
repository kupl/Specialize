From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_e6fc2320a3ef32e62016.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "e6fc2320a3ef32e6201642642a3abd17b40026659ab40cc1176e22cba6c83535".

  Definition witness_state : State :=
    {| stack := [VInt 2 true; VInt 40 false];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CInt :=
    @Build_CertifiedInput CInt witness_state I.

  Definition mutated_guard (input : CertifiedInput CInt) : bool :=
    match stack (input_state CInt input) with
    | rhs :: lhs :: _ => is_exact_value_ignoring_compactness CInt lhs && is_fast_value CInt rhs
    | _ => false
    end.

  Definition fast_helper_precondition
      (input : CertifiedInput CInt) : bool :=
    guard_compare CInt input.

  Definition mutated_specialized
      (input : CertifiedInput CInt) : Outcome :=
    if mutated_guard input then
      if fast_helper_precondition input then
        match stack (input_state CInt input) with
        | rhs :: lhs :: rest =>
            finish_compare (input_state CInt input) rest
              (generic_value_compare
                (compare_op (input_state CInt input)) lhs rhs)
        | _ => raise_without_pop
            (input_state CInt input) EInternalInvariant
        end
      else raise_without_pop (input_state CInt input) EInternalInvariant
    else Deoptimized (input_state CInt input).

  Theorem removed_guard_reaches_helper_precondition_failure :
    mutated_guard witness = true /\
    fast_helper_precondition witness = false.
  Proof. split; reflexivity. Qed.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_compare CInt witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_compare (input_state CInt witness)).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_e6fc2320a3ef32e62016.

Print Assumptions GuardMutation_e6fc2320a3ef32e62016.removed_guard_reaches_helper_precondition_failure.
Print Assumptions GuardMutation_e6fc2320a3ef32e62016.guard_necessary.
