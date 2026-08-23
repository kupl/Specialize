From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.
From CRIS.cpython_float_binary Require Import BinaryOpFloat.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_f6ccce1f0d9fa8e9aa0a.
  Import CPythonAddInt CPythonFloatBinary.

  Definition mutation_identity : string := "f6ccce1f0d9fa8e9aa0a476ac35896142fd13ad7b8053dfcad255d44b3793b52".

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
          | Some a, Some b => finish s rest (trusted_BinaryOpSubtractFloat a b)
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition witness : State :=
    {| stack := [VFloatSubclass 2 (VString "override"); VFloat 40]; ip := 7%nat; exc := None |}.

  Theorem guard_necessary :
    mutated_guard witness = true /\
    guard_subtract_float witness = false /\
    ~ contextual_refinement
        (mutated_specialized witness) (generic_binary_subtract witness).
  Proof.
    split; [reflexivity|]. split; [reflexivity|].
    intros Href.
    unfold contextual_refinement, outcome_observes in Href.
    specialize (Href (observe (mutated_specialized witness)) eq_refl).
    discriminate Href.
  Qed.
End GuardMutation_f6ccce1f0d9fa8e9aa0a.

Print Assumptions GuardMutation_f6ccce1f0d9fa8e9aa0a.guard_necessary.
