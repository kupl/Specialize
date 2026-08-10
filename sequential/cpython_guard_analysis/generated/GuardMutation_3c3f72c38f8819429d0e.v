From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_3c3f72c38f8819429d0e.
  Import CPythonAddInt.

  Definition mutation_identity : string := "3c3f72c38f8819429d0e5a2f237cbc17949be274d40a046fb792338b21487e6a".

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
          | Some a, Some b => finish s rest (trusted_PyCompactLong_Subtract a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VExactInt 2; VIntSubclass 40 (VString "override")]; ip := 7%nat; exc := None |}.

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
End GuardMutation_3c3f72c38f8819429d0e.

Print Assumptions GuardMutation_3c3f72c38f8819429d0e.guard_necessary.
