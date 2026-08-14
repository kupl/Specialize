From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_4beb25ad2ee53459317c.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "4beb25ad2ee53459317c50dc97fead3fc1625e616fdd4c226352770aeba720ad".

  Definition witness_state : State :=
    {| stack := [VString [2%nat]; VStringSubclass [40%nat] true];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CString :=
    @Build_CertifiedInput CString witness_state (@or_introl (CEq = CEq) (CEq = CNe) eq_refl).

  Definition mutated_guard (input : CertifiedInput CString) : bool :=
    match stack (input_state CString input) with
    | rhs :: lhs :: _ => is_fast_value_including_subclasses CString lhs && is_fast_value CString rhs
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
End GuardMutation_4beb25ad2ee53459317c.

Print Assumptions GuardMutation_4beb25ad2ee53459317c.guard_necessary.
