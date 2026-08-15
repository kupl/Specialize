From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_576aa58b4ec7af76f3a6.
  Import CPythonUnicodeAdd.

  Definition mutation_identity : string := "576aa58b4ec7af76f3a699d86d3c2a939b3152d37c98f746d30bb09aada440ff".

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
End GuardMutation_576aa58b4ec7af76f3a6.

Print Assumptions GuardMutation_576aa58b4ec7af76f3a6.safe_relaxation.
