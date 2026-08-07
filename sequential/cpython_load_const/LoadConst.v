From Stdlib Require Import Bool List.
Import ListNotations.

Module CPythonLoadConst.
  (** Logical object identity plus the producer-side immortality classifier.
      Reference-count representation is outside the initial observation
      profile, but constructor preconditions remain explicit contracts. *)
  Inductive value : Type :=
  | VConst (identity : nat) (is_immortal : bool).

  Inductive exception : Type := EBadConstIndex.

  Record State : Type := {
    constants : list value;
    oparg : nat;
    stack : list value;
    ip : nat;
    exc : option exception;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State) (error : exception)
  | Deoptimized (state : State).

  Definition lookup (s : State) : option value :=
    nth_error (constants s) (oparg s).

  Definition push (s : State) (v : value) : State :=
    {| constants := constants s;
       oparg := oparg s;
       stack := v :: stack s;
       ip := S (ip s);
       exc := None |}.

  (** Imaginary specifications for the three stack-reference constructors.
      The report records these definitions as trusted contract boundaries. *)
  Definition trusted_FromPyObjectNew (v : value) : value := v.
  Definition trusted_FromPyObjectNewMortal (v : value) : value := v.
  Definition trusted_FromPyObjectImmortal (v : value) : value := v.

  Definition generic_load_const (s : State) : Outcome :=
    match lookup s with
    | Some v => Normal (push s (trusted_FromPyObjectNew v))
    | None => Raised s EBadConstIndex
    end.

  Definition guard_immortal (s : State) : bool :=
    match lookup s with
    | Some (VConst _ true) => true
    | _ => false
    end.

  Definition guard_mortal (s : State) : bool :=
    match lookup s with
    | Some (VConst _ false) => true
    | _ => false
    end.

  Definition immortal_precondition (s : State) : Prop :=
    exists identity, lookup s = Some (VConst identity true).

  Definition mortal_precondition (s : State) : Prop :=
    exists identity, lookup s = Some (VConst identity false).

  Definition specialized_immortal (s : State) : Outcome :=
    if guard_immortal s then
      match lookup s with
      | Some v => Normal (push s (trusted_FromPyObjectImmortal v))
      | None => Raised s EBadConstIndex
      end
    else Deoptimized s.

  Definition specialized_mortal (s : State) : Outcome :=
    if guard_mortal s then
      match lookup s with
      | Some v => Normal (push s (trusted_FromPyObjectNewMortal v))
      | None => Raised s EBadConstIndex
      end
    else Deoptimized s.

  Definition deopt (s : State) : State := s.
  Definition contextual_refinement (impl spec : Outcome) : Prop := impl = spec.

  Theorem immortal_guard_sufficient :
    forall s, guard_immortal s = true -> immortal_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_immortal in Hguard.
    destruct (lookup s) as [[identity immortal]|] eqn:Hlookup;
      try discriminate.
    destruct immortal; try discriminate.
    exists identity. exact Hlookup.
  Qed.

  Theorem mortal_guard_sufficient :
    forall s, guard_mortal s = true -> mortal_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_mortal in Hguard.
    destruct (lookup s) as [[identity immortal]|] eqn:Hlookup;
      try discriminate.
    destruct immortal; try discriminate.
    exists identity. exact Hlookup.
  Qed.

  Theorem immortal_refinement :
    forall s,
      guard_immortal s = true ->
      contextual_refinement (specialized_immortal s) (generic_load_const s).
  Proof.
    intros s Hguard.
    destruct (immortal_guard_sufficient s Hguard) as [identity Hlookup].
    unfold specialized_immortal, generic_load_const, contextual_refinement.
    rewrite Hguard, Hlookup. reflexivity.
  Qed.

  Theorem mortal_refinement :
    forall s,
      guard_mortal s = true ->
      contextual_refinement (specialized_mortal s) (generic_load_const s).
  Proof.
    intros s Hguard.
    destruct (mortal_guard_sufficient s Hguard) as [identity Hlookup].
    unfold specialized_mortal, generic_load_const, contextual_refinement.
    rewrite Hguard, Hlookup. reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall s,
      contextual_refinement
        (generic_load_const (deopt s)) (generic_load_const s).
  Proof. intros s. reflexivity. Qed.

  Definition dispatch_immortal (s : State) : Outcome :=
    match specialized_immortal s with
    | Deoptimized s' => generic_load_const s'
    | out => out
    end.

  Definition dispatch_mortal (s : State) : Outcome :=
    match specialized_mortal s with
    | Deoptimized s' => generic_load_const s'
    | out => out
    end.

  Theorem dispatch_immortal_matches_generic :
    forall s, dispatch_immortal s = generic_load_const s.
  Proof.
    intros s.
    unfold dispatch_immortal, specialized_immortal.
    destruct (guard_immortal s) eqn:Hguard.
    - destruct (immortal_guard_sufficient s Hguard) as [identity Hlookup].
      unfold generic_load_const. rewrite Hlookup. reflexivity.
    - reflexivity.
  Qed.

  Theorem dispatch_mortal_matches_generic :
    forall s, dispatch_mortal s = generic_load_const s.
  Proof.
    intros s.
    unfold dispatch_mortal, specialized_mortal.
    destruct (guard_mortal s) eqn:Hguard.
    - destruct (mortal_guard_sufficient s Hguard) as [identity Hlookup].
      unfold generic_load_const. rewrite Hlookup. reflexivity.
    - reflexivity.
  Qed.
End CPythonLoadConst.

Print Assumptions CPythonLoadConst.immortal_refinement.
Print Assumptions CPythonLoadConst.mortal_refinement.
Print Assumptions CPythonLoadConst.dispatch_immortal_matches_generic.
Print Assumptions CPythonLoadConst.dispatch_mortal_matches_generic.
