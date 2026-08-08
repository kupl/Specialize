From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_a3ff7f2224f8e76e8a06.
  Import CPythonAddInt.

  Definition mutation_identity : string := "a3ff7f2224f8e76e8a069d95e81f37f8cae71deda44a0e206db6ed030040adf3".


  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_compact_int lhs && is_int_including_subclasses rhs
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | rhs :: lhs :: rest =>
          match int_payload lhs, int_payload rhs with
          | Some a, Some b => finish s rest (trusted_PyCompactLong_Multiply a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VIntSubclass 2 (VString "override"); VExactInt 40]; ip := 7%nat; exc := None |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_multiply_int witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_multiply witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End GuardMutation_a3ff7f2224f8e76e8a06.

Print Assumptions GuardMutation_a3ff7f2224f8e76e8a06.guard_necessary.
