From Stdlib Require Import List String Bool ZArith PeanoNat.
From CRIS.common Require Import CRIS.

Import ListNotations.
Open Scope Z_scope.

(** Logical one-step/resumption semantics for CPython 3.15.0b4's [SEND_*]
    specializations.  Generator-frame transfer is represented by its eventual
    yield/return/error behavior; that relation to concrete frame execution is
    an explicit imaginary specification at the source-construction boundary.
    Reference counting, allocation failure, tracing/profiling, Tier 2/JIT,
    signals, and free-threaded execution are outside this profile. *)
Module CPythonSend.
  Inductive SendKind : Type :=
  | SendGen
  | SendVirtual
  | SendAsyncGen.

  Inductive SendBehavior : Type :=
  | BehaviorYield (payload : Z)
  | BehaviorReturn (payload : Z)
  | BehaviorError.

  Inductive value : Type :=
  | VNone
  | VPayload (payload : Z)
  | VGenerator
      (tag : nat) (is_coroutine : bool)
      (behavior : SendBehavior) (ready : bool)
  | VVirtual
      (tag : nat) (items : list Z) (error_at : option nat)
  | VAsyncGenASend (tag : nat) (behavior : SendBehavior)
  | VOther (tag : nat) (behavior : SendBehavior)
  | VNull
  | VTaggedIndex (index : nat).

  Inductive exception : Type :=
  | ESendError
  | EFrameHookObserved
  | EStackUnderflow
  | EMarkerProtocol
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    oparg : nat;
    pep523_hooked : bool;
  }.

  Inductive Outcome : Type :=
  | SentYield (state : State)
  | SentReturn (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition yielded
      (s : State) (rest : list value) (receiver marker result : value)
      : Outcome :=
    SentYield
      {| stack := result :: marker :: receiver :: rest;
         ip := S (ip s);
         exc := None;
         oparg := oparg s;
         pep523_hooked := pep523_hooked s |}.

  Definition returned
      (s : State) (rest : list value) (receiver marker result : value)
      : Outcome :=
    SentReturn
      {| stack := result :: marker :: receiver :: rest;
         ip := ip s + oparg s + 2;
         exc := None;
         oparg := oparg s;
         pep523_hooked := pep523_hooked s |}.

  Definition raised (s : State) (e : exception) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some e;
         oparg := oparg s;
         pep523_hooked := pep523_hooked s |}.

  (** Shared imaginary contract for generator resumption, [_PyIter_Send], and
      the direct async-generator helper. *)
  Definition perform_behavior
      (s : State) (rest : list value) (receiver marker : value)
      (behavior : SendBehavior) : Outcome :=
    match behavior with
    | BehaviorYield payload =>
        yielded s rest receiver marker (VPayload payload)
    | BehaviorReturn payload =>
        returned s rest receiver marker (VPayload payload)
    | BehaviorError => raised s ESendError
    end.

  Definition virtual_step
      (s : State) (rest : list value) (receiver : value)
      (items : list Z) (error_at : option nat) (index : nat) : Outcome :=
    match error_at with
    | Some failing_index =>
        if Nat.eqb index failing_index then raised s ESendError
        else
          match nth_error items index with
          | Some item =>
              yielded s rest receiver (VTaggedIndex (S index))
                (VPayload item)
          | None => returned s rest receiver (VTaggedIndex index) VNone
          end
    | None =>
        match nth_error items index with
        | Some item =>
            yielded s rest receiver (VTaggedIndex (S index)) (VPayload item)
        | None => returned s rest receiver (VTaggedIndex index) VNone
        end
    end.

  Definition iter_send
      (s : State) (rest : list value) (receiver marker : value) : Outcome :=
    match receiver with
    | VGenerator _ _ behavior ready =>
        if ready then perform_behavior s rest receiver marker behavior
        else raised s ESendError
    | VAsyncGenASend _ behavior =>
        perform_behavior s rest receiver marker behavior
    | VOther _ behavior => perform_behavior s rest receiver marker behavior
    | _ => raised s ESendError
    end.

  (** The ordered tail of generic [_SEND].  A non-NULL marker and [None]
      select the virtual protocol before [_PyIter_Send]. *)
  Definition generic_after_gen
      (s : State) (rest : list value) (receiver marker sent : value)
      : Outcome :=
    match marker, sent, receiver with
    | VTaggedIndex index, VNone, VVirtual _ items error_at =>
        virtual_step s rest receiver items error_at index
    | VTaggedIndex _, VNone, _ => raised s EMarkerProtocol
    | _, _, _ => iter_send s rest receiver marker
    end.

  (** Ordered generic semantics: exact generator/coroutine inlining precedes
      the virtual-marker branch, which precedes [_PyIter_Send]. *)
  Definition generic_send (s : State) : Outcome :=
    match stack s with
    | sent :: marker ::
        VGenerator tag is_coroutine behavior ready :: rest =>
        if pep523_hooked s then raised s EFrameHookObserved
        else if ready then
          perform_behavior s rest
            (VGenerator tag is_coroutine behavior ready) marker behavior
        else generic_after_gen s rest
          (VGenerator tag is_coroutine behavior ready) marker sent
    | sent :: marker :: receiver :: rest =>
        generic_after_gen s rest receiver marker sent
    | _ => raised s EStackUnderflow
    end.

  (** These are exactly the bytecode-side guards.  In particular,
      [SEND_VIRTUAL] does not recheck [_tp_iteritem] or taggedness, and
      [SEND_ASYNC_GEN] does not recheck the NULL-marker protocol. *)
  Definition guard_send (kind : SendKind) (s : State) : bool :=
    match kind, stack s with
    | SendGen,
        _ :: _ :: VGenerator _ _ _ ready :: _ =>
        andb (negb (pep523_hooked s)) ready
    | SendVirtual, VNone :: VNull :: _ => false
    | SendVirtual, VNone :: _ :: _ :: _ => true
    | SendAsyncGen, _ :: _ :: VAsyncGenASend _ _ :: _ => true
    | _, _ => false
    end.

  (** Installation facts join [_Py_Specialize_Send]'s ordered type/slot
      selector with the bytecode producer's marker protocol. *)
  Definition installation_precondition
      (kind : SendKind) (s : State) : Prop :=
    match kind with
    | SendGen =>
        exists sent marker tag is_coroutine behavior rest,
          stack s =
            sent :: marker ::
              VGenerator tag is_coroutine behavior true :: rest /\
          pep523_hooked s = false
    | SendVirtual =>
        exists index tag items error_at rest,
          stack s =
            VNone :: VTaggedIndex index ::
              VVirtual tag items error_at :: rest
    | SendAsyncGen =>
        exists sent tag behavior rest,
          stack s =
            sent :: VNull :: VAsyncGenASend tag behavior :: rest
    end.

  Definition fast_path_precondition := installation_precondition.

  Definition fast_step (kind : SendKind) (s : State) : Outcome :=
    match kind, stack s with
    | SendGen,
        _ :: marker :: VGenerator tag is_coroutine behavior _ :: rest =>
        perform_behavior s rest
          (VGenerator tag is_coroutine behavior true) marker behavior
    | SendVirtual,
        VNone :: VTaggedIndex index :: VVirtual tag items error_at :: rest =>
        virtual_step s rest (VVirtual tag items error_at)
          items error_at index
    | SendAsyncGen,
        _ :: marker :: VAsyncGenASend tag behavior :: rest =>
        perform_behavior s rest (VAsyncGenASend tag behavior) marker behavior
    | _, _ => raised s EInternalInvariant
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_send (kind : SendKind) (s : State) : Outcome :=
    if guard_send kind s
    then fast_step kind s
    else Deoptimized (deopt s).

  Definition guard_send_gen_without_pep523 (s : State) : bool :=
    match stack s with
    | _ :: _ :: VGenerator _ _ _ ready :: _ => ready
    | _ => false
    end.

  Definition specialized_send_gen_without_pep523 (s : State) : Outcome :=
    if guard_send_gen_without_pep523 s
    then fast_step SendGen s
    else Deoptimized (deopt s).

  Definition send_gen_pep523_witness : State :=
    {| stack :=
         [VNone; VNull;
          VGenerator 7 false (BehaviorYield 11) true];
       ip := 5;
       exc := None;
       oparg := 3;
       pep523_hooked := true |}.

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem send_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      guard_send kind s = true ->
      fast_path_precondition kind s.
  Proof. intros kind s Hinstall _. exact Hinstall. Qed.

  Lemma fast_step_matches_generic :
    forall kind s,
      fast_path_precondition kind s ->
      fast_step kind s = generic_send s.
  Proof.
    intros kind [stk pc pending arg pep] Hpre.
    unfold fast_path_precondition, installation_precondition in Hpre.
    destruct kind; simpl in Hpre.
    - destruct Hpre as
        (sent & marker & tag & is_coro & behavior & rest & Hstack & Hpep).
      subst stk pep. reflexivity.
    - destruct Hpre as
        (index & tag & items & error_at & rest & Hstack).
      subst stk. reflexivity.
    - destruct Hpre as (sent & tag & behavior & rest & Hstack).
      subst stk. reflexivity.
  Qed.

  Theorem send_refinement :
    forall kind s,
      installation_precondition kind s ->
      guard_send kind s = true ->
      contextual_refinement
        (specialized_send kind s)
        (generic_send s).
  Proof.
    intros kind s Hinstall Hguard.
    unfold contextual_refinement, specialized_send.
    rewrite Hguard.
    apply fast_step_matches_generic.
    exact Hinstall.
  Qed.

  Theorem send_deopt_preservation :
    forall kind s,
      guard_send kind s = false ->
      contextual_refinement
        (generic_send (deopt s))
        (generic_send s).
  Proof. reflexivity. Qed.

  Theorem send_gen_pep523_guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. repeat split; try reflexivity; intros H; discriminate H. Qed.

  Definition dispatch_send (kind : SendKind) (s : State) : Outcome :=
    if guard_send kind s
    then specialized_send kind s
    else generic_send (deopt s).

  Theorem dispatch_send_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_send kind s)
        (generic_send s).
  Proof.
    intros kind s Hinstall.
    unfold dispatch_send.
    destruct (guard_send kind s) eqn:Hguard.
    - apply send_refinement; assumption.
    - eapply send_deopt_preservation. exact Hguard.
  Qed.

  Definition virtual_protocol_counterexample : State :=
    {| stack := [VNone; VTaggedIndex 0;
                  VAsyncGenASend 4 (BehaviorYield 17)];
       ip := 5; exc := None; oparg := 3; pep523_hooked := false |}.

  (** The runtime virtual guards accept a non-NULL marker without proving
      that the receiver's current type still owns [_tp_iteritem]. *)
  Theorem virtual_runtime_guard_misses_iteritem_protocol :
    guard_send SendVirtual virtual_protocol_counterexample = true /\
    ~ installation_precondition SendVirtual virtual_protocol_counterexample /\
    ~ contextual_refinement
        (specialized_send SendVirtual virtual_protocol_counterexample)
        (generic_send virtual_protocol_counterexample).
  Proof.
    split; first reflexivity.
    split.
    - intros (index & tag & items & error_at & rest & Hstack).
      discriminate Hstack.
    - unfold contextual_refinement, specialized_send.
      simpl. discriminate.
  Qed.

  Definition async_marker_counterexample : State :=
    {| stack := [VNone; VTaggedIndex 0;
                  VAsyncGenASend 8 (BehaviorYield 23)];
       ip := 9; exc := None; oparg := 4; pep523_hooked := false |}.

  (** Exact async-asend type alone is insufficient.  With a tagged marker and
      [None], generic [_SEND] takes the virtual branch before [_PyIter_Send],
      while the specialized rule calls [_PyAsyncGenASend_Send] directly. *)
  Theorem async_runtime_guard_misses_null_marker_protocol :
    guard_send SendAsyncGen async_marker_counterexample = true /\
    ~ installation_precondition SendAsyncGen async_marker_counterexample /\
    ~ contextual_refinement
        (specialized_send SendAsyncGen async_marker_counterexample)
        (generic_send async_marker_counterexample).
  Proof.
    split; first reflexivity.
    split.
    - intros (sent & tag & behavior & rest & Hstack).
      discriminate Hstack.
    - unfold contextual_refinement, specialized_send.
      simpl. discriminate.
  Qed.
End CPythonSend.

Print Assumptions CPythonSend.send_guard_sufficient.
Print Assumptions CPythonSend.send_refinement.
Print Assumptions CPythonSend.send_deopt_preservation.
Print Assumptions CPythonSend.send_gen_pep523_guard_necessary.
Print Assumptions CPythonSend.dispatch_send_matches_generic.
Print Assumptions CPythonSend.virtual_runtime_guard_misses_iteritem_protocol.
Print Assumptions CPythonSend.async_runtime_guard_misses_null_marker_protocol.
