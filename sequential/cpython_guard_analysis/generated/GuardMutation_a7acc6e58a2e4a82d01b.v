From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_a7acc6e58a2e4a82d01b.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "a7acc6e58a2e4a82d01bc23ddaf3fecd95ef900752ee0a6d39c95d9f3c19db89".

  Definition payload_two : float_value :=
    {| float_rank := 2; float_is_nan := false |}.
  Definition payload_forty : float_value :=
    {| float_rank := 40; float_is_nan := false |}.

  Definition witness_state : State :=
    {| stack := [VFloat payload_two; VFloatSubclass payload_forty true];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CFloat :=
    @Build_CertifiedInput CFloat witness_state I.

  Definition mutated_guard (input : CertifiedInput CFloat) : bool :=
    match stack (input_state CFloat input) with
    | rhs :: lhs :: _ => is_fast_value_including_subclasses CFloat lhs && is_fast_value CFloat rhs
    | _ => false
    end.

  Definition mutated_specialized
      (input : CertifiedInput CFloat) : Outcome :=
    if mutated_guard input then
      match stack (input_state CFloat input) with
      | rhs :: lhs :: rest =>
          finish_compare (input_state CFloat input) rest
            (generic_value_compare
              (compare_op (input_state CFloat input))
              (erase_comparison_override lhs)
              (erase_comparison_override rhs))
      | _ => raise_without_pop
          (input_state CFloat input) EInternalInvariant
      end
    else Deoptimized (input_state CFloat input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_compare CFloat witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_compare (input_state CFloat witness)).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_a7acc6e58a2e4a82d01b.

Print Assumptions GuardMutation_a7acc6e58a2e4a82d01b.guard_necessary.
