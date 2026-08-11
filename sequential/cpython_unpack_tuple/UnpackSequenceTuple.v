From Stdlib Require Import List String Bool.
From CRIS.common Require Import CRIS.

Import ListNotations.

(** Logical model for CPython 3.15.0b4's UNPACK_SEQUENCE_TUPLE. *)
Module CPythonUnpackTuple.
  Inductive value : Type :=
  | VExactTuple (items : list value)
  | VTupleSubclass (physical_items iter_override : list value)
  | VExactList (items : list value) (lock_available : bool)
  | VListSubclass
      (physical_items iter_override : list value)
      (lock_available : bool)
  | VIterable (yielded : list value)
  | VAtom (tag : nat).

  Inductive exception : Type :=
  | EValueError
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
      (s : State) (rest values : list value) : Outcome :=
    Normal {| stack := values ++ rest; ip := S (ip s); exc := None |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e |}.

  Definition finish_if_arity
      (oparg : nat) (s : State) (rest values : list value) : Outcome :=
    if Nat.eqb (length values) oparg
    then finish s rest values
    else raise_without_pop s EValueError.

  (** Generic iterable semantics. Tuple subclasses may run user-defined
      iteration, represented by [iter_override]. *)
  Definition generic_unpack (oparg : nat) (s : State) : Outcome :=
    match stack s with
    | seq :: rest =>
        match seq with
        | VExactTuple items => finish_if_arity oparg s rest items
        | VTupleSubclass _ iter_override =>
            finish_if_arity oparg s rest iter_override
        | VExactList items _ => finish_if_arity oparg s rest items
        | VListSubclass _ iter_override _ =>
            finish_if_arity oparg s rest iter_override
        | VIterable yielded => finish_if_arity oparg s rest yielded
        | VAtom _ => raise_without_pop s ETypeError
        end
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition guard_unpack_tuple (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactTuple items :: _ => Nat.eqb (length items) oparg
    | _ => false
    end.

  Definition fast_path_precondition (oparg : nat) (s : State) : Prop :=
    exists items rest,
      stack s = VExactTuple items :: rest /\
      Nat.eqb (length items) oparg = true.

  (** Trusted contract for the direct tuple-items loop in
      [_UNPACK_SEQUENCE_TUPLE]. Reference-counting effects are excluded. *)
  Definition trusted_unpack_exact_tuple (items : list value) : list value :=
    items.

  Definition deopt (s : State) : State := s.

  Definition specialized_unpack_tuple (oparg : nat) (s : State) : Outcome :=
    if guard_unpack_tuple oparg s then
      match stack s with
      | VExactTuple items :: rest =>
          finish s rest (trusted_unpack_exact_tuple items)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem unpack_tuple_guard_sufficient :
    forall oparg s,
      guard_unpack_tuple oparg s = true ->
      fast_path_precondition oparg s.
  Proof.
    intros oparg [stk pc pending] Hguard.
    destruct stk as [|seq rest]; first discriminate.
    destruct seq as
      [items|physical override|items lock|physical override lock|yielded|tag];
      simpl in Hguard; try discriminate.
    exists items, rest. split; first reflexivity. exact Hguard.
  Qed.

  Theorem unpack_tuple_refinement :
    forall oparg s,
      guard_unpack_tuple oparg s = true ->
      contextual_refinement
        (specialized_unpack_tuple oparg s)
        (generic_unpack oparg s).
  Proof.
    intros oparg s Hguard.
    destruct (unpack_tuple_guard_sufficient oparg s Hguard)
      as (items & rest & Hstack & Harity).
    unfold contextual_refinement, specialized_unpack_tuple.
    rewrite Hguard.
    rewrite Hstack.
    unfold generic_unpack, finish_if_arity.
    rewrite Hstack.
    rewrite Harity.
    reflexivity.
  Qed.

  Theorem unpack_tuple_deopt_preservation :
    forall oparg s,
      guard_unpack_tuple oparg s = false ->
      contextual_refinement
        (generic_unpack oparg (deopt s))
        (generic_unpack oparg s).
  Proof. reflexivity. Qed.

  (** Exact-list specialization.  [lock_available] represents the runtime
      [LOCK_OBJECT] guard; it is always trivial in the initial GIL profile but
      remains explicit so the extracted DEOPT edge is not erased. *)
  Definition guard_unpack_list (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactList items lock_available :: _ =>
        lock_available && Nat.eqb (length items) oparg
    | _ => false
    end.

  Definition list_fast_path_precondition (oparg : nat) (s : State) : Prop :=
    exists items rest,
      stack s = VExactList items true :: rest /\
      Nat.eqb (length items) oparg = true.

  Definition trusted_unpack_exact_list (items : list value) : list value :=
    items.

  Definition specialized_unpack_list (oparg : nat) (s : State) : Outcome :=
    if guard_unpack_list oparg s then
      match stack s with
      | VExactList items _ :: rest =>
          finish s rest (trusted_unpack_exact_list items)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem unpack_list_guard_sufficient :
    forall oparg s,
      guard_unpack_list oparg s = true ->
      list_fast_path_precondition oparg s.
  Proof.
    intros oparg [stk pc pending] Hguard.
    destruct stk as [|seq rest]; first discriminate.
    destruct seq as
      [items|physical override|items lock|physical override lock|yielded|tag];
      simpl in Hguard; try discriminate.
    apply andb_true_iff in Hguard as [Hlock Harity].
    destruct lock; simpl in Hlock; try discriminate.
    exists items, rest. split; [reflexivity|exact Harity].
  Qed.

  Theorem unpack_list_refinement :
    forall oparg s,
      guard_unpack_list oparg s = true ->
      contextual_refinement
        (specialized_unpack_list oparg s)
        (generic_unpack oparg s).
  Proof.
    intros oparg s Hguard.
    destruct (unpack_list_guard_sufficient oparg s Hguard)
      as (items & rest & Hstack & Harity).
    unfold contextual_refinement, specialized_unpack_list.
    rewrite Hguard. rewrite Hstack.
    unfold generic_unpack, finish_if_arity. rewrite Hstack. rewrite Harity.
    reflexivity.
  Qed.

  Theorem unpack_list_deopt_preservation :
    forall oparg s,
      guard_unpack_list oparg s = false ->
      contextual_refinement
        (generic_unpack oparg (deopt s))
        (generic_unpack oparg s).
  Proof. reflexivity. Qed.

  (** [UNPACK_SEQUENCE_TWO_TUPLE] is installed only for bytecode operand 2;
      its generated source certificate validates that installation invariant.
      Consequently this semantics fixes the generic operand to 2. *)
  Definition guard_unpack_two_tuple (s : State) : bool :=
    match stack s with
    | VExactTuple items :: _ => Nat.eqb (length items) 2
    | _ => false
    end.

  Definition two_tuple_fast_path_precondition (s : State) : Prop :=
    exists item0 item1 rest,
      stack s = VExactTuple [item0; item1] :: rest.

  Definition specialized_unpack_two_tuple (s : State) : Outcome :=
    if guard_unpack_two_tuple s then
      match stack s with
      | VExactTuple items :: rest =>
          finish s rest (trusted_unpack_exact_tuple items)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem unpack_two_tuple_guard_sufficient :
    forall s,
      guard_unpack_two_tuple s = true ->
      two_tuple_fast_path_precondition s.
  Proof.
    intros [stk pc pending] Hguard.
    destruct stk as [|seq rest]; first discriminate.
    destruct seq as
      [items|physical override|items lock|physical override lock|yielded|tag];
      simpl in Hguard; try discriminate.
    destruct items as [|item0 tail]; simpl in Hguard; try discriminate.
    destruct tail as [|item1 tail]; simpl in Hguard; try discriminate.
    destruct tail; simpl in Hguard; try discriminate.
    exists item0, item1, rest. reflexivity.
  Qed.

  Theorem unpack_two_tuple_refinement :
    forall s,
      guard_unpack_two_tuple s = true ->
      contextual_refinement
        (specialized_unpack_two_tuple s)
        (generic_unpack 2 s).
  Proof.
    intros s Hguard.
    destruct (unpack_two_tuple_guard_sufficient s Hguard)
      as (item0 & item1 & rest & Hstack).
    unfold contextual_refinement, specialized_unpack_two_tuple.
    rewrite Hguard. rewrite Hstack.
    unfold generic_unpack, finish_if_arity. rewrite Hstack. reflexivity.
  Qed.

  Theorem unpack_two_tuple_deopt_preservation :
    forall s,
      guard_unpack_two_tuple s = false ->
      contextual_refinement
        (generic_unpack 2 (deopt s))
        (generic_unpack 2 s).
  Proof. reflexivity. Qed.

  Definition dispatch_unpack_tuple (oparg : nat) (s : State) : Outcome :=
    if guard_unpack_tuple oparg s
    then specialized_unpack_tuple oparg s
    else generic_unpack oparg (deopt s).

  Theorem dispatch_unpack_tuple_matches_generic :
    forall oparg s,
      dispatch_unpack_tuple oparg s = generic_unpack oparg s.
  Proof.
    intros oparg s. unfold dispatch_unpack_tuple.
    destruct (guard_unpack_tuple oparg s) eqn:Hguard.
    - apply unpack_tuple_refinement. exact Hguard.
    - reflexivity.
  Qed.

  Definition dispatch_unpack_list (oparg : nat) (s : State) : Outcome :=
    if guard_unpack_list oparg s
    then specialized_unpack_list oparg s
    else generic_unpack oparg (deopt s).

  Theorem dispatch_unpack_list_matches_generic :
    forall oparg s,
      dispatch_unpack_list oparg s = generic_unpack oparg s.
  Proof.
    intros oparg s. unfold dispatch_unpack_list.
    destruct (guard_unpack_list oparg s) eqn:Hguard.
    - apply unpack_list_refinement. exact Hguard.
    - reflexivity.
  Qed.

  Definition dispatch_unpack_two_tuple (s : State) : Outcome :=
    if guard_unpack_two_tuple s
    then specialized_unpack_two_tuple s
    else generic_unpack 2 (deopt s).

  Theorem dispatch_unpack_two_tuple_matches_generic :
    forall s,
      dispatch_unpack_two_tuple s = generic_unpack 2 s.
  Proof.
    intros s. unfold dispatch_unpack_two_tuple.
    destruct (guard_unpack_two_tuple s) eqn:Hguard.
    - apply unpack_two_tuple_refinement. exact Hguard.
    - reflexivity.
  Qed.

  Definition guard_tuple_weakened (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactTuple items :: _
    | VTupleSubclass items _ :: _ => Nat.eqb (length items) oparg
    | _ => false
    end.

  Definition specialized_unpack_weakened (oparg : nat) (s : State) : Outcome :=
    if guard_tuple_weakened oparg s then
      match stack s with
      | VExactTuple items :: rest
      | VTupleSubclass items _ :: rest => finish s rest items
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition subclass_counterexample : State :=
    {| stack := [VTupleSubclass [VAtom 0] [VAtom 1]];
       ip := 5;
       exc := None |}.

  Theorem weakened_tuple_guard_is_unsound :
    guard_tuple_weakened 1 subclass_counterexample = true /\
    guard_unpack_tuple 1 subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_weakened 1 subclass_counterexample)
        (generic_unpack 1 subclass_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.

  (** The list exactness guard has the same protocol-dispatch role as the
      tuple guard.  A list subclass may override iteration even though the
      inherited physical list payload remains directly readable. *)
  Definition guard_list_weakened (oparg : nat) (s : State) : bool :=
    match stack s with
    | VExactList items lock_available :: _
    | VListSubclass items _ lock_available :: _ =>
        lock_available && Nat.eqb (length items) oparg
    | _ => false
    end.

  Definition specialized_unpack_list_weakened
      (oparg : nat) (s : State) : Outcome :=
    if guard_list_weakened oparg s then
      match stack s with
      | VExactList items _ :: rest
      | VListSubclass items _ _ :: rest => finish s rest items
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition list_subclass_counterexample : State :=
    {| stack := [VListSubclass [VAtom 0] [VAtom 1] true];
       ip := 5;
       exc := None |}.

  Theorem weakened_list_guard_is_unsound :
    guard_list_weakened 1 list_subclass_counterexample = true /\
    guard_unpack_list 1 list_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_weakened 1 list_subclass_counterexample)
        (generic_unpack 1 list_subclass_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.

  Definition guard_two_tuple_weakened (s : State) : bool :=
    match stack s with
    | VExactTuple items :: _
    | VTupleSubclass items _ :: _ => Nat.eqb (length items) 2
    | _ => false
    end.

  Definition specialized_unpack_two_tuple_weakened (s : State) : Outcome :=
    if guard_two_tuple_weakened s then
      match stack s with
      | VExactTuple items :: rest
      | VTupleSubclass items _ :: rest => finish s rest items
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition two_tuple_subclass_counterexample : State :=
    {| stack :=
         [VTupleSubclass [VAtom 0; VAtom 1] [VAtom 2; VAtom 3]];
       ip := 5;
       exc := None |}.

  Theorem weakened_two_tuple_guard_is_unsound :
    guard_two_tuple_weakened two_tuple_subclass_counterexample = true /\
    guard_unpack_two_tuple two_tuple_subclass_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_weakened
           two_tuple_subclass_counterexample)
        (generic_unpack 2 two_tuple_subclass_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.

  (** Deleting an arity guard lets a direct-payload path run outside the
      installer's physical precondition.  The logical fast projection below
      returns the available payload; the generic operation raises ValueError.
      Unsafe out-of-bounds C execution itself is deliberately not run. *)
  Definition guard_tuple_without_arity (s : State) : bool :=
    match stack s with
    | VExactTuple _ :: _ => true
    | _ => false
    end.

  Definition specialized_unpack_tuple_without_arity (s : State) : Outcome :=
    match stack s with
    | VExactTuple items :: rest => finish s rest items
    | _ => Deoptimized (deopt s)
    end.

  Definition tuple_arity_counterexample : State :=
    {| stack := [VExactTuple []]; ip := 5; exc := None |}.

  Theorem tuple_arity_guard_is_necessary :
    guard_tuple_without_arity tuple_arity_counterexample = true /\
    guard_unpack_tuple 1 tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_tuple_without_arity tuple_arity_counterexample)
        (generic_unpack 1 tuple_arity_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.

  Definition guard_list_without_arity (s : State) : bool :=
    match stack s with
    | VExactList _ lock_available :: _ => lock_available
    | _ => false
    end.

  Definition specialized_unpack_list_without_arity (s : State) : Outcome :=
    if guard_list_without_arity s then
      match stack s with
      | VExactList items _ :: rest => finish s rest items
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition list_arity_counterexample : State :=
    {| stack := [VExactList [] true]; ip := 5; exc := None |}.

  Theorem list_arity_guard_is_necessary :
    guard_list_without_arity list_arity_counterexample = true /\
    guard_unpack_list 1 list_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_list_without_arity list_arity_counterexample)
        (generic_unpack 1 list_arity_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.

  Definition specialized_unpack_two_tuple_without_arity (s : State) : Outcome :=
    match stack s with
    | VExactTuple items :: rest => finish s rest items
    | _ => Deoptimized (deopt s)
    end.

  Definition two_tuple_arity_counterexample : State :=
    {| stack := [VExactTuple [VAtom 0]]; ip := 5; exc := None |}.

  Theorem two_tuple_arity_guard_is_necessary :
    guard_tuple_without_arity two_tuple_arity_counterexample = true /\
    guard_unpack_two_tuple two_tuple_arity_counterexample = false /\
    ~ contextual_refinement
        (specialized_unpack_two_tuple_without_arity
           two_tuple_arity_counterexample)
        (generic_unpack 2 two_tuple_arity_counterexample).
  Proof. repeat split; try reflexivity; discriminate. Qed.
End CPythonUnpackTuple.

Print Assumptions CPythonUnpackTuple.unpack_tuple_guard_sufficient.
Print Assumptions CPythonUnpackTuple.unpack_tuple_refinement.
Print Assumptions CPythonUnpackTuple.unpack_tuple_deopt_preservation.
Print Assumptions CPythonUnpackTuple.unpack_list_guard_sufficient.
Print Assumptions CPythonUnpackTuple.unpack_list_refinement.
Print Assumptions CPythonUnpackTuple.unpack_list_deopt_preservation.
Print Assumptions CPythonUnpackTuple.unpack_two_tuple_guard_sufficient.
Print Assumptions CPythonUnpackTuple.unpack_two_tuple_refinement.
Print Assumptions CPythonUnpackTuple.unpack_two_tuple_deopt_preservation.
Print Assumptions CPythonUnpackTuple.weakened_tuple_guard_is_unsound.
Print Assumptions CPythonUnpackTuple.weakened_list_guard_is_unsound.
Print Assumptions CPythonUnpackTuple.weakened_two_tuple_guard_is_unsound.
Print Assumptions CPythonUnpackTuple.tuple_arity_guard_is_necessary.
Print Assumptions CPythonUnpackTuple.list_arity_guard_is_necessary.
Print Assumptions CPythonUnpackTuple.two_tuple_arity_guard_is_necessary.
