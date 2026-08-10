From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_84438438c23e9e801d91.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "84438438c23e9e801d91d8ce1b3ed4d3876f478054f08952ade1f782c3cf6834".

  Definition witness_state : State :=
    {| stack := [VIntSubclass 2 true true; VInt 40 true];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CInt :=
    @Build_CertifiedInput CInt witness_state I.

  Definition mutated_guard (input : CertifiedInput CInt) : bool :=
    match stack (input_state CInt input) with
    | rhs :: lhs :: _ => is_fast_value CInt lhs && is_fast_value_including_subclasses CInt rhs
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
End GuardMutation_84438438c23e9e801d91.

Print Assumptions GuardMutation_84438438c23e9e801d91.guard_necessary.
