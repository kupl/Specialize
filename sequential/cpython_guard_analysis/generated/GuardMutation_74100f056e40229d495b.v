From Stdlib Require Import List String ZArith Bool.
From CRIS.cpython_add_int Require Import BinaryOpAddInt.

Import ListNotations.
Open Scope Z_scope.
Open Scope string_scope.

Module GuardMutation_74100f056e40229d495b.
  Import CPythonAddInt.

  Definition mutation_identity : string := "74100f056e40229d495bb73c216369ab9e84f8d8c132e11dd4562b06695ca934".


  Definition mutated_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => is_int_including_subclasses lhs && is_exact_compact_int rhs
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
End GuardMutation_74100f056e40229d495b.

Print Assumptions GuardMutation_74100f056e40229d495b.guard_necessary.
