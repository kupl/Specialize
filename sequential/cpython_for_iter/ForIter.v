From Stdlib Require Import List String Bool ZArith PeanoNat.
From CRIS.common Require Import CRIS.

Import ListNotations.
Open Scope Z_scope.

(** Logical one-step semantics for CPython 3.15.0b4's [FOR_ITER_*]
    specializations.  The model observes the bytecode-visible result after a
    successful next step, normal loop exhaustion, an exception, or deopt.
    Reference counting, allocation failure, free-threaded execution,
    tracing/profiling, and Tier 2/JIT are outside this profile. *)
Module CPythonForIter.
  Inductive ForIterKind : Type :=
  | IterList
  | IterTuple
  | IterRange
  | IterGen
  | IterVirtual.

  Inductive value : Type :=
  | VItem (payload : Z)
  | VList (tag : nat) (items : list Z)
  | VTuple (tag : nat) (items : list Z)
  (** A list/tuple subtype may implement the ordinary iterator protocol and
      return itself from [__iter__].  Unlike the exact builtins, that path
      carries a NULL marker rather than the tagged index consumed by the
      specialized list/tuple fast paths. *)
  | VListSubclass (tag : nat) (items : list Z)
  | VTupleSubclass (tag : nat) (items : list Z)
  | VRange (current step : Z) (remaining : nat)
  | VGenerator (tag : nat) (items : list Z) (ready : bool)
  | VVirtual (tag : nat) (items : list Z) (error_at : option nat)
  | VNull
  | VTaggedIndex (index : nat)
  | VOther (tag : nat).

  Inductive exception : Type :=
  | EIteratorError
  | EFrameHookObserved
  | EStackUnderflow
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    oparg : nat;
    pep523_hooked : bool;
  }.

  Inductive Outcome : Type :=
  | Yielded (state : State)
  | Exhausted (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition yielded
      (s : State) (rest : list value) (iter marker item : value) : Outcome :=
    Yielded
      {| stack := item :: marker :: iter :: rest;
         ip := S (ip s);
         exc := None;
         oparg := oparg s;
         pep523_hooked := pep523_hooked s |}.

  Definition exhausted (s : State) (rest : list value) : Outcome :=
    Exhausted
      {| stack := rest;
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

  Definition indexed_step
      (s : State) (rest : list value) (iter : value)
      (items : list Z) (index : nat) : Outcome :=
    match nth_error items index with
    | Some item =>
        yielded s rest iter (VTaggedIndex (S index)) (VItem item)
    | None => exhausted s rest
    end.

  Definition virtual_step
      (s : State) (rest : list value) (iter : value)
      (items : list Z) (error_at : option nat) (index : nat) : Outcome :=
    match error_at with
    | Some failing_index =>
        if Nat.eqb index failing_index then raised s EIteratorError
        else indexed_step s rest iter items index
    | None => indexed_step s rest iter items index
    end.

  Definition range_step
      (s : State) (rest : list value) (current step : Z)
      (remaining : nat) : Outcome :=
    match remaining with
    | O => exhausted s rest
    | S remaining' =>
        yielded s rest (VRange (current + step) step remaining') VNull
          (VItem current)
    end.

  Definition generator_step
      (s : State) (rest : list value) (tag : nat)
      (items : list Z) (ready : bool) : Outcome :=
    if ready then
      match items with
      | [] => exhausted s rest
      | item :: items' =>
          yielded s rest (VGenerator tag items' true) VNull (VItem item)
      end
    else raised s EIteratorError.

  Definition subclass_iterator_step
      (s : State) (rest : list value) (iter : value)
      (items : list Z) : Outcome :=
    match items with
    | [] => exhausted s rest
    | item :: items' =>
        let iter' :=
          match iter with
          | VListSubclass tag _ => VListSubclass tag items'
          | VTupleSubclass tag _ => VTupleSubclass tag items'
          | _ => iter
          end in
        yielded s rest iter' VNull (VItem item)
    end.

  (** This follows [_PyForIter_VirtualIteratorNext]: a tagged marker selects
      [_tp_iteritem], while NULL selects [tp_iternext]. *)
  Definition generic_for_iter (s : State) : Outcome :=
    match stack s with
    | VTaggedIndex index :: VList tag items :: rest =>
        indexed_step s rest (VList tag items) items index
    | VTaggedIndex index :: VTuple tag items :: rest =>
        indexed_step s rest (VTuple tag items) items index
    | VTaggedIndex index :: VVirtual tag items error_at :: rest =>
        virtual_step s rest (VVirtual tag items error_at)
          items error_at index
    | VTaggedIndex _ :: _ :: _ => raised s EIteratorError
    | VNull :: VRange current step remaining :: rest =>
        range_step s rest current step remaining
    | VNull :: VGenerator tag items ready :: rest =>
        (** A PEP 523 evaluator may observably replace generator frame
            evaluation.  [EFrameHookObserved] is one explicit behavior of
            that external hook, used as a trusted existential witness; the
            direct-frame specialization is sound only when the hook is off. *)
        if pep523_hooked s then raised s EFrameHookObserved
        else generator_step s rest tag items ready
    | VNull :: VListSubclass tag items :: rest =>
        subclass_iterator_step s rest (VListSubclass tag items) items
    | VNull :: VTupleSubclass tag items :: rest =>
        subclass_iterator_step s rest (VTupleSubclass tag items) items
    | VNull :: _ :: _ => raised s EIteratorError
    | _ :: _ :: _ => raised s EIteratorError
    | _ => raised s EStackUnderflow
    end.

  (** Runtime guards intentionally match the bytecode-side checks.  Marker
      protocol facts that are only asserted in C remain installation facts. *)
  Definition guard_for_iter (kind : ForIterKind) (s : State) : bool :=
    match kind with
    | IterList =>
        match stack s with _ :: VList _ _ :: _ => true | _ => false end
    | IterTuple =>
        match stack s with _ :: VTuple _ _ :: _ => true | _ => false end
    | IterRange =>
        match stack s with _ :: VRange _ _ _ :: _ => true | _ => false end
    | IterGen =>
        match stack s with
        | _ :: VGenerator _ _ ready :: _ =>
            andb (negb (pep523_hooked s)) ready
        | _ => false
        end
    | IterVirtual =>
        match stack s with VNull :: _ => false | _ :: _ => true | _ => false end
    end.

  Definition installation_precondition
      (kind : ForIterKind) (s : State) : Prop :=
    match kind with
    | IterList =>
        exists index tag items rest,
          stack s = VTaggedIndex index :: VList tag items :: rest
    | IterTuple =>
        exists index tag items rest,
          stack s = VTaggedIndex index :: VTuple tag items :: rest
    | IterRange =>
        exists current step remaining rest,
          stack s = VNull :: VRange current step remaining :: rest
    | IterGen =>
        exists tag items rest,
          stack s = VNull :: VGenerator tag items true :: rest /\
          pep523_hooked s = false
    | IterVirtual =>
        exists index tag items error_at rest,
          stack s =
            VTaggedIndex index :: VVirtual tag items error_at :: rest
    end.

  Definition fast_path_precondition := installation_precondition.

  Definition fast_step (kind : ForIterKind) (s : State) : Outcome :=
    match kind, stack s with
    | IterList, VTaggedIndex index :: VList tag items :: rest =>
        indexed_step s rest (VList tag items) items index
    | IterTuple, VTaggedIndex index :: VTuple tag items :: rest =>
        indexed_step s rest (VTuple tag items) items index
    | IterRange, VNull :: VRange current step remaining :: rest =>
        range_step s rest current step remaining
    | IterGen, VNull :: VGenerator tag items ready :: rest =>
        generator_step s rest tag items ready
    | IterVirtual,
        VTaggedIndex index :: VVirtual tag items error_at :: rest =>
        virtual_step s rest (VVirtual tag items error_at)
          items error_at index
    | _, _ => raised s EInternalInvariant
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_for_iter
      (kind : ForIterKind) (s : State) : Outcome :=
    if guard_for_iter kind s
    then fast_step kind s
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem for_iter_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      guard_for_iter kind s = true ->
      fast_path_precondition kind s.
  Proof. intros kind s Hinstall _. exact Hinstall. Qed.

  Lemma fast_step_matches_generic :
    forall kind s,
      fast_path_precondition kind s ->
      fast_step kind s = generic_for_iter s.
  Proof.
    intros kind [stk pc pending arg pep] Hpre.
    unfold fast_path_precondition, installation_precondition in Hpre.
    destruct kind; simpl in Hpre.
    - destruct Hpre as (index & tag & items & rest & Hstack).
      subst stk. reflexivity.
    - destruct Hpre as (index & tag & items & rest & Hstack).
      subst stk. reflexivity.
    - destruct Hpre as (current & step & remaining & rest & Hstack).
      subst stk. reflexivity.
    - destruct Hpre as (tag & items & rest & Hstack & Hpep).
      subst stk. subst pep. reflexivity.
    - destruct Hpre as (index & tag & items & error_at & rest & Hstack).
      subst stk. reflexivity.
  Qed.

  Theorem for_iter_refinement :
    forall kind s,
      installation_precondition kind s ->
      guard_for_iter kind s = true ->
      contextual_refinement
        (specialized_for_iter kind s)
        (generic_for_iter s).
  Proof.
    intros kind s Hinstall Hguard.
    unfold contextual_refinement, specialized_for_iter.
    rewrite Hguard.
    apply fast_step_matches_generic.
    exact Hinstall.
  Qed.

  Theorem for_iter_deopt_preservation :
    forall kind s,
      guard_for_iter kind s = false ->
      contextual_refinement
        (generic_for_iter (deopt s))
        (generic_for_iter s).
  Proof. reflexivity. Qed.

  Definition dispatch_for_iter
      (kind : ForIterKind) (s : State) : Outcome :=
    if guard_for_iter kind s
    then specialized_for_iter kind s
    else generic_for_iter (deopt s).

  Theorem dispatch_for_iter_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_for_iter kind s)
        (generic_for_iter s).
  Proof.
    intros kind s Hinstall.
    unfold dispatch_for_iter.
    destruct (guard_for_iter kind s) eqn:Hguard.
    - apply for_iter_refinement; assumption.
    - eapply for_iter_deopt_preservation. exact Hguard.
  Qed.

  Definition range_marker_counterexample : State :=
    {| stack := [VTaggedIndex 0; VRange 5 1 1];
       ip := 10; exc := None; oparg := 3; pep523_hooked := false |}.

  (** Exact range type is not sufficient: the specialized rule assumes the
      NULL marker established by the installer, whereas generic dispatch uses
      the tagged marker to select the virtual protocol. *)
  Theorem range_runtime_guard_misses_marker_protocol :
    guard_for_iter IterRange range_marker_counterexample = true /\
    ~ installation_precondition IterRange range_marker_counterexample /\
    ~ contextual_refinement
        (specialized_for_iter IterRange range_marker_counterexample)
        (generic_for_iter range_marker_counterexample).
  Proof.
    split; first reflexivity.
    split.
    - intros (current & step & remaining & rest & Hstack).
      discriminate Hstack.
    - unfold contextual_refinement, specialized_for_iter.
      simpl. discriminate.
  Qed.

  Definition virtual_protocol_counterexample : State :=
    {| stack := [VTaggedIndex 0; VOther 7];
       ip := 4; exc := None; oparg := 2; pep523_hooked := false |}.

  (** The virtual runtime guard checks only non-NULL.  Calling a missing
      [_tp_iteritem] is excluded by the source-derived GET_ITER protocol fact. *)
  Theorem virtual_runtime_guard_misses_iteritem_protocol :
    guard_for_iter IterVirtual virtual_protocol_counterexample = true /\
    ~ installation_precondition IterVirtual virtual_protocol_counterexample /\
    ~ contextual_refinement
        (specialized_for_iter IterVirtual virtual_protocol_counterexample)
        (generic_for_iter virtual_protocol_counterexample).
  Proof.
    split; first reflexivity.
    split.
    - intros (index & tag & items & error_at & rest & Hstack).
      discriminate Hstack.
    - unfold contextual_refinement, specialized_for_iter.
      simpl. discriminate.
  Qed.
End CPythonForIter.

Print Assumptions CPythonForIter.for_iter_guard_sufficient.
Print Assumptions CPythonForIter.for_iter_refinement.
Print Assumptions CPythonForIter.for_iter_deopt_preservation.
Print Assumptions CPythonForIter.dispatch_for_iter_matches_generic.
Print Assumptions CPythonForIter.range_runtime_guard_misses_marker_protocol.
Print Assumptions CPythonForIter.virtual_runtime_guard_misses_iteritem_protocol.
