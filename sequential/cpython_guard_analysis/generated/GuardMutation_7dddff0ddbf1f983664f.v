From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_7dddff0ddbf1f983664f.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "7dddff0ddbf1f983664fdbbafc6e1a8cf93e71e4218d1fc964dcd2a0dabbe297".

  Definition witness_state : State :=
    {| stack := [VInt 2 true; VIntSubclass 40 true true];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CInt :=
    @Build_CertifiedInput CInt witness_state I.

  Definition mutated_guard (input : CertifiedInput CInt) : bool :=
    match stack (input_state CInt input) with
    | rhs :: lhs :: _ => is_fast_value_including_subclasses CInt lhs && is_fast_value CInt rhs
    | _ => false
    end.

  Definition mutated_specialized
      (input : CertifiedInput CInt) : Outcome :=
    if mutated_guard input then
      match stack (input_state CInt input) with
      | rhs :: lhs :: rest =>
          finish_compare (input_state CInt input) rest
            (generic_value_compare
              (compare_op (input_state CInt input))
              (erase_comparison_override lhs)
              (erase_comparison_override rhs))
      | _ => raise_without_pop
          (input_state CInt input) EInternalInvariant
      end
    else Deoptimized (input_state CInt input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_compare CInt witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_compare (input_state CInt witness)).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_7dddff0ddbf1f983664f.

Print Assumptions GuardMutation_7dddff0ddbf1f983664f.guard_necessary.
