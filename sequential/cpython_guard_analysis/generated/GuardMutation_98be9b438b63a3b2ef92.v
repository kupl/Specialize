From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_98be9b438b63a3b2ef92.
  Import CPythonAddInt.

  Definition mutation_identity : string := "98be9b438b63a3b2ef92167638a4cbe3dfbb884b09bc651ec6724f4a2890a14c".

  Definition is_int_including_unbounded_subclasses (v : value) : bool :=
    match v with
    | VExactInt _ | VIntSubclass _ _ => true
    | _ => false
    end.


  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_int_including_unbounded_subclasses lhs && is_exact_compact_int rhs
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | rhs :: lhs :: rest =>
          match int_payload lhs, int_payload rhs with
          | Some a, Some b => finish s rest (trusted_PyCompactLong_Add a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VExactInt 2; VIntSubclass 40 (VString "override")]; ip := 7%nat; exc := None |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_add_int witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_add witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End GuardMutation_98be9b438b63a3b2ef92.

Print Assumptions GuardMutation_98be9b438b63a3b2ef92.guard_necessary.
