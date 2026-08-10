From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_d9c10aad3d7a1cdef40e.
  Import CPythonAddInt.

  Definition mutation_identity : string := "d9c10aad3d7a1cdef40e9093aff6e98fa119e0fe571859af4baa419a026c9c4d".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_compact_int lhs && is_exact_int rhs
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
    {| stack := [VExactInt compact_limit; VExactInt 2]; ip := 7%nat; exc := None |}.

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
End GuardMutation_d9c10aad3d7a1cdef40e.

Print Assumptions GuardMutation_d9c10aad3d7a1cdef40e.removed_guard_reaches_helper_precondition_failure.
Print Assumptions GuardMutation_d9c10aad3d7a1cdef40e.guard_necessary.
