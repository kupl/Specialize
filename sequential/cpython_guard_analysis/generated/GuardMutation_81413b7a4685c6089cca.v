From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_compare_op Require Import CompareOp.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_81413b7a4685c6089cca.
  Import CPythonCompareOp.

  Definition mutation_identity : string := "81413b7a4685c6089cca6ee1b631514933dff3a72cb3b62882fbc577d5181ae9".

  Definition is_int_including_unbounded_subclasses (item : value) : bool :=
    match item with
    | VInt _ _ | VIntSubclass _ _ _ => true
    | _ => false
    end.

  Definition witness_state : State :=
    {| stack := [VInt 2 true; VIntSubclass 40 true true];
       ip := 7%nat;
       exc := None;
       compare_op := CEq |}.

  Definition witness : CertifiedInput CInt :=
    @Build_CertifiedInput CInt witness_state I.

  Definition mutated_guard (input : CertifiedInput CInt) : bool :=
    match stack (input_state CInt input) with
    | rhs :: lhs :: _ => is_int_including_unbounded_subclasses lhs && is_fast_value CInt rhs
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
End GuardMutation_81413b7a4685c6089cca.

Print Assumptions GuardMutation_81413b7a4685c6089cca.guard_necessary.
