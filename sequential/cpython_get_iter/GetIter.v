From Stdlib Require Import List String Bool.
From CRIS.common Require Import CRIS.

Import ListNotations.

(** Logical semantics for CPython 3.15.0b4's [GET_ITER_SELF] and
    [GET_ITER_VIRTUAL] specializations.  Reference counting, tracing, and
    free-threaded execution are outside this initial profile. *)
Module CPythonGetIter.
  Inductive GetIterKind : Type :=
  | IterSelf
  | IterVirtual.

  Inductive value : Type :=
  | VIterable
      (tag : nat)
      (has_virtual_iteritem : bool)
      (has_self_iter : bool)
  | VNull
  | VTaggedIndex (index : nat)
  | VOther (tag : nat).

  Inductive exception : Type :=
  | ETypeError
  | EStackUnderflow
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish
      (s : State) (rest : list value) (iterable marker : value) : Outcome :=
    Normal
      {| stack := marker :: iterable :: rest;
         ip := S (ip s);
         exc := None |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e |}.

  (** This ordering is source-significant: [_PyEval_GetIter] checks
      [_tp_iteritem] before [tp_iter == PyObject_SelfIter]. *)
  Definition generic_get_iter (s : State) : Outcome :=
    match stack s with
    | VIterable tag true self_iter :: rest =>
        finish s rest (VIterable tag true self_iter) (VTaggedIndex 0)
    | VIterable tag false true :: rest =>
        finish s rest (VIterable tag false true) VNull
    | VIterable _ false false :: _ => raise_without_pop s ETypeError
    | VNull :: _ | VTaggedIndex _ :: _ | VOther _ :: _ =>
        raise_without_pop s ETypeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition guard_get_iter (kind : GetIterKind) (s : State) : bool :=
    match stack s with
    | VIterable _ has_virtual self_iter :: _ =>
        match kind with
        | IterSelf => self_iter
        | IterVirtual => has_virtual
        end
    | _ => false
    end.

  (** The virtual rule needs no extra installation fact because its runtime
      guard rechecks the source selector.  The self rule must carry the
      negative fact established by the preceding, returning virtual branch. *)
  Definition installation_precondition
      (kind : GetIterKind) (s : State) : Prop :=
    match kind, stack s with
    | IterSelf, VIterable _ has_virtual _ :: _ =>
        negb has_virtual = true
    | IterSelf, _ => True
    | IterVirtual, _ => True
    end.

  Definition fast_path_precondition
      (kind : GetIterKind) (s : State) : Prop :=
    match kind with
    | IterSelf =>
        exists tag rest,
          stack s = VIterable tag false true :: rest
    | IterVirtual =>
        exists tag self_iter rest,
          stack s = VIterable tag true self_iter :: rest
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_get_iter
      (kind : GetIterKind) (s : State) : Outcome :=
    if guard_get_iter kind s then
      match stack s with
      | VIterable tag has_virtual self_iter :: rest =>
          let iterable := VIterable tag has_virtual self_iter in
          match kind with
          | IterSelf => finish s rest iterable VNull
          | IterVirtual => finish s rest iterable (VTaggedIndex 0)
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem get_iter_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      guard_get_iter kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending] Hinstall Hguard.
    destruct kind.
    - destruct stk as [|v rest]; first discriminate.
      destruct v as [tag has_virtual self_iter| |index|other];
        simpl in Hguard; try discriminate.
      destruct has_virtual; simpl in Hinstall; try discriminate.
      destruct self_iter; simpl in Hguard; try discriminate.
      exists tag, rest. reflexivity.
    - destruct stk as [|v rest]; first discriminate.
      destruct v as [tag has_virtual self_iter| |index|other];
        simpl in Hguard; try discriminate.
      destruct has_virtual; simpl in Hguard; try discriminate.
      exists tag, self_iter, rest. reflexivity.
  Qed.

  Theorem get_iter_refinement :
    forall kind s,
      installation_precondition kind s ->
      guard_get_iter kind s = true ->
      contextual_refinement
        (specialized_get_iter kind s)
        (generic_get_iter s).
  Proof.
    intros kind s Hinstall Hguard.
    destruct kind.
    - destruct (get_iter_guard_sufficient IterSelf s Hinstall Hguard)
        as (tag & rest & Hstack).
      unfold contextual_refinement, specialized_get_iter.
      rewrite Hguard. rewrite Hstack.
      unfold generic_get_iter. rewrite Hstack.
      reflexivity.
    - destruct (get_iter_guard_sufficient IterVirtual s Hinstall Hguard)
        as (tag & self_iter & rest & Hstack).
      unfold contextual_refinement, specialized_get_iter.
      rewrite Hguard. rewrite Hstack.
      unfold generic_get_iter. rewrite Hstack.
      reflexivity.
  Qed.

  Theorem get_iter_deopt_preservation :
    forall kind s,
      guard_get_iter kind s = false ->
      contextual_refinement
        (generic_get_iter (deopt s))
        (generic_get_iter s).
  Proof. reflexivity. Qed.

  Definition dispatch_get_iter
      (kind : GetIterKind) (s : State) : Outcome :=
    if guard_get_iter kind s
    then specialized_get_iter kind s
    else generic_get_iter (deopt s).

  Theorem dispatch_get_iter_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_get_iter kind s)
        (generic_get_iter s).
  Proof.
    intros kind s Hinstall.
    unfold dispatch_get_iter.
    destruct (guard_get_iter kind s) eqn:Hguard.
    - apply get_iter_refinement; assumption.
    - eapply get_iter_deopt_preservation. exact Hguard.
  Qed.

  (** A raw runtime-guard counterexample.  A state whose type exposes both
      protocols is accepted by [GET_ITER_SELF], while generic execution gives
      virtual iteration precedence and pushes tagged zero. *)
  Definition self_precedence_counterexample : State :=
    {| stack := [VIterable 7 true true]; ip := 4; exc := None |}.

  Theorem self_runtime_guard_misses_virtual_precedence :
    guard_get_iter IterSelf self_precedence_counterexample = true /\
    ~ installation_precondition IterSelf self_precedence_counterexample /\
    ~ contextual_refinement
        (specialized_get_iter IterSelf self_precedence_counterexample)
        (generic_get_iter self_precedence_counterexample).
  Proof.
    repeat split; simpl; try reflexivity; discriminate.
  Qed.

  (** Source-level repair candidate for [GET_ITER_SELF]: reject the virtual
      route before applying the existing self-iterator guard.  This is the
      logical image of adding

        [EXIT_IF(tp->_tp_iteritem != NULL);]

      before the existing [tp_iter != PyObject_SelfIter] exit. *)
  Definition guard_get_iter_self_with_virtual_precedence
      (s : State) : bool :=
    match stack s with
    | VIterable _ has_virtual self_iter :: _ =>
        andb (negb has_virtual) self_iter
    | _ => false
    end.

  Theorem self_precedence_guard_establishes_installation_precondition :
    forall s,
      guard_get_iter_self_with_virtual_precedence s = true ->
      installation_precondition IterSelf s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|value rest]; simpl in Hguard; try discriminate.
    destruct value as [tag has_virtual self_iter| |index|other];
      simpl in Hguard; try discriminate.
    destruct has_virtual; simpl in Hguard; try discriminate.
    reflexivity.
  Qed.

  Theorem self_precedence_guard_implies_runtime_guard :
    forall s,
      guard_get_iter_self_with_virtual_precedence s = true ->
      guard_get_iter IterSelf s = true.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|value rest]; simpl in Hguard; try discriminate.
    destruct value as [tag has_virtual self_iter| |index|other];
      simpl in Hguard; try discriminate.
    destruct has_virtual; simpl in Hguard; try discriminate.
    destruct self_iter; simpl in Hguard; try discriminate.
    reflexivity.
  Qed.

  Theorem self_precedence_guard_refinement :
    forall s,
      guard_get_iter_self_with_virtual_precedence s = true ->
      contextual_refinement
        (specialized_get_iter IterSelf s)
        (generic_get_iter s).
  Proof.
    intros s Hguard.
    apply get_iter_refinement.
    - exact
        (self_precedence_guard_establishes_installation_precondition
          s Hguard).
    - exact (self_precedence_guard_implies_runtime_guard s Hguard).
  Qed.

  Theorem self_precedence_guard_rejects_counterexample :
    guard_get_iter_self_with_virtual_precedence
      self_precedence_counterexample = false.
  Proof. reflexivity. Qed.
End CPythonGetIter.

Print Assumptions CPythonGetIter.get_iter_guard_sufficient.
Print Assumptions CPythonGetIter.get_iter_refinement.
Print Assumptions CPythonGetIter.get_iter_deopt_preservation.
Print Assumptions CPythonGetIter.dispatch_get_iter_matches_generic.
Print Assumptions CPythonGetIter.self_runtime_guard_misses_virtual_precedence.
Print Assumptions CPythonGetIter.self_precedence_guard_refinement.
Print Assumptions CPythonGetIter.self_precedence_guard_rejects_counterexample.
