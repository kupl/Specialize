From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_83be542e1837ac2e837b.
  Import CPythonAddInt.

  Definition mutation_identity : string := "83be542e1837ac2e837bce16ceb6d5b3edf838c03adc1f6629e293ab0dd4610b".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_int lhs && is_exact_compact_int rhs
    | _ => false
    end.

  (** [_PyCompactLong_*] asserts this physical precondition before reading
      operands with [_PyLong_CompactValue].  The mutation admits a state that
      cannot invoke the trusted helper contract. *)
  Definition compact_helper_precondition (s : State) : bool :=
    guard_subtract_int s.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      if compact_helper_precondition s then
        match stack s with
        | VExactInt b :: VExactInt a :: rest =>
            finish s rest (trusted_PyCompactLong_Subtract a b)
        | _ => raise_without_pop s EInternalInvariant
        end
      else raise_without_pop s EInternalInvariant
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VExactInt 2; VExactInt compact_limit]; ip := 7%nat; exc := None |}.

  Theorem removed_guard_reaches_helper_precondition_failure :
    mutated_guard witness = true /\
    compact_helper_precondition witness = false.
  Proof. split; reflexivity. Qed.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_subtract_int witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_subtract witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End GuardMutation_83be542e1837ac2e837b.

Print Assumptions GuardMutation_83be542e1837ac2e837b.removed_guard_reaches_helper_precondition_failure.
Print Assumptions GuardMutation_83be542e1837ac2e837b.guard_necessary.
