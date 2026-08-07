From Stdlib Require Import List Bool.

Import ListNotations.

(** GIL-profile logical semantics for CPython 3.15.0b4's
    [CONTAINS_OP_DICT] and [CONTAINS_OP_SET].  Exact dict/frozendict and
    set/frozenset values carry the abstract outcome of their native
    membership helper.  A subclass carries separate raw-layout and generic
    protocol outcomes so that weakening the exact-family guard is observable. *)
Module CPythonContainsOp.
  Inductive ContainsKind : Type :=
  | ContainsDict
  | ContainsSet.

  Inductive exception : Type :=
  | EHashError
  | ETypeError
  | EInternalInvariant.

  Inductive MembershipResult : Type :=
  | Member (present : bool)
  | MembershipRaised (error : exception).

  Inductive value : Type :=
  | VKey (identity : nat)
  | VBool (truth : bool)
  | VExactDict (result : MembershipResult)
  | VExactFrozenDict (result : MembershipResult)
  | VExactSet (result : MembershipResult)
  | VExactFrozenSet (result : MembershipResult)
  | VDictSubclass
      (raw_dict_result generic_protocol_result : MembershipResult)
  | VSetSubclass
      (raw_set_result generic_protocol_result : MembershipResult)
  | VCustomContainer (generic_protocol_result : MembershipResult).

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    invert_membership : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition finish (s : State) (rest : list value) (present : bool) : Outcome :=
    Normal
      {| stack := VBool (xorb present (invert_membership s)) :: rest;
         ip := S (ip s);
         exc := None;
         invert_membership := invert_membership s |}.

  Definition raise_membership (s : State) (error : exception) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some error;
         invert_membership := invert_membership s |}.

  Definition apply_result
      (s : State) (rest : list value) (result : MembershipResult) : Outcome :=
    match result with
    | Member present => finish s rest present
    | MembershipRaised error => raise_membership s error
    end.

  (** Trusted protocol boundary for [PySequence_Contains].  On exact built-in
      containers its [sq_contains] slot has the same abstract result as the
      direct helper.  Subclasses and custom containers may execute a distinct
      protocol implementation. *)
  Definition generic_membership_result (container : value) : MembershipResult :=
    match container with
    | VExactDict result
    | VExactFrozenDict result
    | VExactSet result
    | VExactFrozenSet result => result
    | VDictSubclass _ generic_result
    | VSetSubclass _ generic_result
    | VCustomContainer generic_result => generic_result
    | _ => MembershipRaised ETypeError
    end.

  Definition generic_contains (s : State) : Outcome :=
    match stack s with
    | container :: _item :: rest =>
        apply_result s rest (generic_membership_result container)
    | _ => raise_membership s EInternalInvariant
    end.

  Definition is_exact_dict_family (container : value) : bool :=
    match container with
    | VExactDict _ | VExactFrozenDict _ => true
    | _ => false
    end.

  Definition is_exact_set_family (container : value) : bool :=
    match container with
    | VExactSet _ | VExactFrozenSet _ => true
    | _ => false
    end.

  Definition guard_contains (kind : ContainsKind) (s : State) : bool :=
    match stack s with
    | container :: _item :: _ =>
        match kind with
        | ContainsDict => is_exact_dict_family container
        | ContainsSet => is_exact_set_family container
        end
    | _ => false
    end.

  Definition fast_path_precondition (kind : ContainsKind) (s : State) : Prop :=
    match kind with
    | ContainsDict =>
        exists item rest result,
          (stack s = VExactDict result :: item :: rest \/
           stack s = VExactFrozenDict result :: item :: rest)
    | ContainsSet =>
        exists item rest result,
          (stack s = VExactSet result :: item :: rest \/
           stack s = VExactFrozenSet result :: item :: rest)
    end.

  Definition direct_membership_result
      (kind : ContainsKind) (container : value) : MembershipResult :=
    match kind, container with
    | ContainsDict, VExactDict result
    | ContainsDict, VExactFrozenDict result
    | ContainsSet, VExactSet result
    | ContainsSet, VExactFrozenSet result => result
    | _, _ => MembershipRaised EInternalInvariant
    end.

  Definition fast_step (kind : ContainsKind) (s : State) : Outcome :=
    match stack s with
    | container :: _item :: rest =>
        apply_result s rest (direct_membership_result kind container)
    | _ => raise_membership s EInternalInvariant
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_contains (kind : ContainsKind) (s : State) : Outcome :=
    if guard_contains kind s
    then fast_step kind s
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem contains_guard_sufficient :
    forall kind s,
      guard_contains kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending invert] Hguard.
    destruct kind; destruct stk as [|container [|item rest]];
      simpl in Hguard |- *; try discriminate;
      destruct container; try discriminate;
      repeat eexists; intuition eauto.
  Qed.

  Theorem contains_refinement :
    forall kind s,
      guard_contains kind s = true ->
      contextual_refinement
        (specialized_contains kind s)
        (generic_contains s).
  Proof.
    intros kind [stk pc pending invert] Hguard.
    destruct kind; destruct stk as [|container [|item rest]];
      simpl in Hguard |- *; try discriminate;
      destruct container; try discriminate;
      reflexivity.
  Qed.

  Theorem contains_deopt_preservation :
    forall kind s,
      guard_contains kind s = false ->
      contextual_refinement
        (generic_contains (deopt s))
        (generic_contains s).
  Proof. reflexivity. Qed.

  Definition dispatch_contains (kind : ContainsKind) (s : State) : Outcome :=
    if guard_contains kind s
    then specialized_contains kind s
    else generic_contains (deopt s).

  Theorem dispatch_contains_matches_generic :
    forall kind s,
      contextual_refinement
        (dispatch_contains kind s)
        (generic_contains s).
  Proof.
    intros kind s. unfold dispatch_contains.
    destruct (guard_contains kind s) eqn:Hguard.
    - apply contains_refinement. exact Hguard.
    - eapply contains_deopt_preservation. exact Hguard.
  Qed.

  Definition weakened_dict_guard (s : State) : bool :=
    match stack s with
    | (VExactDict _ | VExactFrozenDict _ | VDictSubclass _ _) :: _ :: _ => true
    | _ => false
    end.

  Definition weakened_dict_fast_step (s : State) : Outcome :=
    match stack s with
    | VDictSubclass raw_result _ :: _item :: rest =>
        apply_result s rest raw_result
    | _ => fast_step ContainsDict s
    end.

  Definition subclass_counterexample_state : State :=
    {| stack :=
         [VDictSubclass (Member true) (Member false); VKey 7];
       ip := 4;
       exc := None;
       invert_membership := false |}.

  Example weakened_dict_subclass_guard_is_unsound :
    guard_contains ContainsDict subclass_counterexample_state = false /\
    weakened_dict_guard subclass_counterexample_state = true /\
    ~ contextual_refinement
        (weakened_dict_fast_step subclass_counterexample_state)
        (generic_contains subclass_counterexample_state).
  Proof. cbv. intuition discriminate. Qed.
End CPythonContainsOp.

Print Assumptions CPythonContainsOp.contains_guard_sufficient.
Print Assumptions CPythonContainsOp.contains_refinement.
Print Assumptions CPythonContainsOp.contains_deopt_preservation.
Print Assumptions CPythonContainsOp.dispatch_contains_matches_generic.
Print Assumptions CPythonContainsOp.weakened_dict_subclass_guard_is_unsound.
