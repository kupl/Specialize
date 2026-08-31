From Stdlib Require Import ZArith Bool Lia.

Open Scope Z_scope.

(** A family-independent proof schema for an inlined Python-frame transfer.

    The continuation result is intentionally abstract.  It may stand for a
    generator yield/exhaust/error result, a Python call result, or any later
    observable behavior.  The only modeled state here is the recursion budget
    which CPython's generic evaluator checks before entering that
    continuation. *)
Module CPythonFrameTransferRecursion.
  Inductive Observation (Continuation : Type) : Type :=
  | Continued (result : Continuation)
  | RecursionError.

  Arguments Continued {Continuation} _.
  Arguments RecursionError {Continuation}.

  Record State (Continuation : Type) : Type := {
    recursion_remaining : Z;
    continuation_result : Continuation;
  }.

  Arguments recursion_remaining {Continuation} _.
  Arguments continuation_result {Continuation} _.

  Definition generic_entry {Continuation}
      (s : State Continuation) : Observation Continuation :=
    if recursion_remaining s <=? 0
    then RecursionError
    else Continued (continuation_result s).

  (** This is the current unsafe shape: [_PUSH_FRAME] decrements the counter,
      but no earlier uop checks it. *)
  Definition unchecked_fast_entry {Continuation}
      (s : State Continuation) : Observation Continuation :=
    Continued (continuation_result s).

  (** CPython's reusable source guard deoptimizes on [remaining <= 1].
      It is conservative at one, where generic entry can still proceed, but
      every accepted fast entry is safely inside the generic domain. *)
  Definition recursion_guard {Continuation}
      (s : State Continuation) : bool :=
    negb (recursion_remaining s <=? 1).

  Definition repaired_dispatch {Continuation}
      (s : State Continuation) : Observation Continuation :=
    if recursion_guard s
    then unchecked_fast_entry s
    else generic_entry s.

  Theorem unchecked_transfer_counterexample :
    forall (Continuation : Type) (result : Continuation),
      let s :=
        {| recursion_remaining := 0;
           continuation_result := result |} in
      generic_entry s = RecursionError /\
      unchecked_fast_entry s = Continued result.
  Proof. intros. split; reflexivity. Qed.

  Theorem recursion_guard_establishes_generic_domain :
    forall (Continuation : Type) (s : State Continuation),
      recursion_guard s = true ->
      0 < recursion_remaining s.
  Proof.
    intros Continuation s Hguard.
    unfold recursion_guard in Hguard.
    apply Bool.negb_true_iff in Hguard.
    apply Z.leb_gt in Hguard. lia.
  Qed.

  Theorem guarded_fast_generic_agreement :
    forall (Continuation : Type) (s : State Continuation),
      recursion_guard s = true ->
      unchecked_fast_entry s = generic_entry s.
  Proof.
    intros Continuation s Hguard.
    unfold generic_entry, unchecked_fast_entry.
    apply recursion_guard_establishes_generic_domain in Hguard.
    apply Z.leb_gt in Hguard. rewrite Hguard. reflexivity.
  Qed.

  Theorem recursion_deopt_preservation :
    forall (Continuation : Type) (s : State Continuation),
      recursion_guard s = false ->
      generic_entry s = generic_entry s.
  Proof. reflexivity. Qed.

  Theorem repaired_conditional_dispatch_refinement :
    forall (Continuation : Type) (s : State Continuation),
      repaired_dispatch s = generic_entry s.
  Proof.
    intros Continuation s.
    unfold repaired_dispatch.
    destruct (recursion_guard s) eqn:Hguard.
    - apply guarded_fast_generic_agreement. exact Hguard.
    - reflexivity.
  Qed.
End CPythonFrameTransferRecursion.

Print Assumptions
  CPythonFrameTransferRecursion.unchecked_transfer_counterexample.
Print Assumptions
  CPythonFrameTransferRecursion.recursion_guard_establishes_generic_domain.
Print Assumptions
  CPythonFrameTransferRecursion.guarded_fast_generic_agreement.
Print Assumptions
  CPythonFrameTransferRecursion.recursion_deopt_preservation.
Print Assumptions
  CPythonFrameTransferRecursion.repaired_conditional_dispatch_refinement.
