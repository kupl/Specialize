From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_b342128f90d7fffbb705.
  Import CPythonAddInt CPythonFloatBinary.

  Definition mutation_identity : string := "b342128f90d7fffbb705946a3e16bb9a19f2d7765ceaa38760bbe6237b50f974".

  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_float_including_subclasses lhs && is_exact_float rhs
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
    {| stack := [VFloat 2; VFloatSubclass 40 (VString "override")]; ip := 7%nat; exc := None |}.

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
End GuardMutation_b342128f90d7fffbb705.

Print Assumptions GuardMutation_b342128f90d7fffbb705.guard_necessary.
