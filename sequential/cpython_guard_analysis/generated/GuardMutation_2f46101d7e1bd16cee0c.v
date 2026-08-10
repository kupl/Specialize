From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_2f46101d7e1bd16cee0c.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "2f46101d7e1bd16cee0c4f6b2d0d1564be499d1c130dff637cb3cdeea9433dd5".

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
End GuardMutation_2f46101d7e1bd16cee0c.

Print Assumptions GuardMutation_2f46101d7e1bd16cee0c.guard_necessary.
