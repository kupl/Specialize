From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_b9d88c9774b3af7e29e4.
  Import CPythonAddInt CPythonFloatBinary.

  Definition mutation_identity : string := "b9d88c9774b3af7e29e4a0712d486f209a262a173bd97260954cae2f1ecfd9e0".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_exact_float lhs && is_float_including_subclasses rhs
    | _ => false
    end.

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s then
      match stack s with
      | rhs :: lhs :: rest =>
          match float_payload lhs, float_payload rhs with
          | Some a, Some b => finish s rest (trusted_BinaryOpMultiplyFloat a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VFloatSubclass 2 (VString "override"); VFloat 40]; ip := 7%nat; exc := None |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_multiply_float witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_multiply witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End GuardMutation_b9d88c9774b3af7e29e4.

Print Assumptions GuardMutation_b9d88c9774b3af7e29e4.guard_necessary.
