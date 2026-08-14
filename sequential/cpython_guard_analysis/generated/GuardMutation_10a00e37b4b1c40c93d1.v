From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_10a00e37b4b1c40c93d1.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "10a00e37b4b1c40c93d117063d93cf83884bcf44522d2bced39f78e76be0e173".

  Definition profile_relaxed_guard (s : State) : bool :=
    match stack s with
    | rhs :: lhs :: _ => exact_unicode lhs && exact_unicode rhs
    | _ => false
    end.

  Definition profile_relaxed_specialized (s : State) : Outcome :=
    if profile_relaxed_guard s then fast_step UnicodeAddInplace s
    else Deoptimized (deopt s).

  Theorem safe_relaxation : forall s,
    installation_precondition UnicodeAddInplace s ->
    profile_relaxed_guard s = true ->
    contextual_refinement
      (profile_relaxed_specialized s)
      (generic_binary_add UnicodeAddInplace s).
  Proof.
    intros [stk local alias next arg pc pending failure] Hinstall Hguard.
    unfold profile_relaxed_guard in Hguard.
    destruct stk as [|rhs [|lhs rest]]; simpl in Hguard; try discriminate.
    destruct lhs; try discriminate. destruct rhs; try discriminate.
    unfold contextual_refinement, profile_relaxed_specialized,
      profile_relaxed_guard. simpl. now destruct failure.
  Qed.
End GuardMutation_10a00e37b4b1c40c93d1.

Print Assumptions GuardMutation_10a00e37b4b1c40c93d1.safe_relaxation.
