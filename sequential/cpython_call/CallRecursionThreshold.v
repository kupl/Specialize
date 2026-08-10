From Stdlib Require Import Bool Arith Lia.

(** A completion-level projection of CPython's shared
    [_CHECK_RECURSION_REMAINING] guard.

    The source guard accepts [remaining > 1].  A proposed shared-helper
    relaxation accepts [remaining > 0].  Most Python-call specializations
    transfer one frame, while [CALL_ALLOC_AND_ENTER_INIT] transfers the init
    cleanup shim and the init frame, consuming two recursion units.  This
    model deliberately observes only that recursion-transfer boundary; the
    surrounding CALL templates establish the other guard and completion
    contracts. *)
Module CPythonCallRecursionThreshold.
  Inductive TransferOutcome : Type :=
  | FramesTransferred (count remaining_after : nat)
  | RecursionRaised.

  Definition original_guard (remaining : nat) : bool :=
    Nat.ltb 1 remaining.

  Definition relaxed_guard (remaining : nat) : bool :=
    Nat.ltb 0 remaining.

  (** Generic frame entry checks that all required recursion units are
      available. *)
  Definition generic_transfer
      (required_frames remaining : nat) : TransferOutcome :=
    if Nat.leb required_frames remaining then
      FramesTransferred required_frames (remaining - required_frames)
    else RecursionRaised.

  (** Once the specialized guard has admitted the path, its frame-transfer
      uops decrement without another recursion-limit check. *)
  Definition specialized_transfer
      (required_frames remaining : nat) : TransferOutcome :=
    FramesTransferred required_frames (remaining - required_frames).

  Definition contextual_refinement
      (implementation specification : TransferOutcome) : Prop :=
    implementation = specification.

  Theorem one_frame_relaxed_refinement :
    forall remaining,
      relaxed_guard remaining = true ->
      contextual_refinement
        (specialized_transfer 1 remaining)
        (generic_transfer 1 remaining).
  Proof.
    intros remaining Hguard.
    destruct remaining as [|remaining]; simpl in Hguard; try discriminate.
    unfold contextual_refinement, specialized_transfer, generic_transfer.
    simpl. reflexivity.
  Qed.

  Theorem relaxation_strictly_extends_original_guard :
    relaxed_guard 1 = true /\ original_guard 1 = false.
  Proof. split; reflexivity. Qed.

  Theorem two_frame_relaxation_refuted :
    relaxed_guard 1 = true /\
    original_guard 1 = false /\
    ~ contextual_refinement
        (specialized_transfer 2 1)
        (generic_transfer 2 1).
  Proof.
    repeat split; try reflexivity. discriminate.
  Qed.

  (** Complete guard deletion is unsafe even for a one-frame transfer. *)
  Theorem one_frame_guard_still_necessary :
    ~ contextual_refinement
        (specialized_transfer 1 0)
        (generic_transfer 1 0).
  Proof. discriminate. Qed.
End CPythonCallRecursionThreshold.

Print Assumptions
  CPythonCallRecursionThreshold.one_frame_relaxed_refinement.
Print Assumptions
  CPythonCallRecursionThreshold.two_frame_relaxation_refuted.
