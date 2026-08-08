From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_2b5a5a3dad9c97a863a1.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "2b5a5a3dad9c97a863a1d44559a77af651d0fcf4963c87c505b948a27cc59f73".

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
End GuardMutation_2b5a5a3dad9c97a863a1.

Print Assumptions GuardMutation_2b5a5a3dad9c97a863a1.guard_necessary.
