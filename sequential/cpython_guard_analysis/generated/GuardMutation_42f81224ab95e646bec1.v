From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_42f81224ab95e646bec1.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "42f81224ab95e646bec11d19ef08a8e5e77ca0ef7360f6a80f35063bae240b3f".

  Definition witness_state : State :=
    {| stack := [VStringSubclass [2%nat] true; VString [40%nat]];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CString :=
    @Build_CertifiedInput CString witness_state (@or_introl (CEq = CEq) (CEq = CNe) eq_refl).

  Definition mutated_guard (input : CertifiedInput CString) : bool :=
    match stack (input_state CString input) with
    | rhs :: lhs :: _ => is_fast_value CString lhs && is_fast_value_including_subclasses CString rhs
    | _ => false
    end.

  Definition mutated_specialized
      (input : CertifiedInput CString) : Outcome :=
    if mutated_guard input then
      match stack (input_state CString input) with
      | rhs :: lhs :: rest =>
          finish_compare (input_state CString input) rest
            (generic_value_compare
              (compare_op (input_state CString input))
              (erase_comparison_override lhs)
              (erase_comparison_override rhs))
      | _ => raise_without_pop
          (input_state CString input) EInternalInvariant
      end
    else Deoptimized (input_state CString input).

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_compare CString witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness)
        (generic_compare (input_state CString witness)).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_42f81224ab95e646bec1.

Print Assumptions GuardMutation_42f81224ab95e646bec1.guard_necessary.
