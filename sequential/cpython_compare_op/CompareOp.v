From Stdlib Require Import List Bool ZArith.
From CRIS.common Require Import CRIS.

Import ListNotations.

Module CPythonCompareOp.
  Inductive compare_kind : Type :=
  | CInt
  | CFloat
  | CString.

  Inductive comparison : Type :=
  | CLt | CLe | CEq | CNe | CGt | CGe.

  Record float_value : Type := {
    float_rank : Z;
    float_is_nan : bool;
  }.

  Inductive value : Type :=
  | VInt (payload : Z) (compact : bool)
  | VIntSubclass
      (payload : Z) (compact : bool) (comparison_override : bool)
  | VFloat (payload : float_value)
  | VFloatSubclass
      (payload : float_value) (comparison_override : bool)
  | VString (codepoints : list nat)
  | VStringSubclass
      (codepoints : list nat) (comparison_override : bool)
  | VBool (result : bool)
  | VSubclass (payload : nat)
  | VOther (payload : nat).

  Inductive exception : Type :=
  | EStackUnderflow
  | EInternalInvariant.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    compare_op : comparison;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition z_compare (op : comparison) (left right : Z) : bool :=
    match op with
    | CLt => Z.ltb left right
    | CLe => Z.leb left right
    | CEq => Z.eqb left right
    | CNe => negb (Z.eqb left right)
    | CGt => Z.ltb right left
    | CGe => Z.leb right left
    end.

  Definition float_compare
      (op : comparison) (left right : float_value) : bool :=
    if float_is_nan left || float_is_nan right then
      match op with CNe => true | _ => false end
    else z_compare op (float_rank left) (float_rank right).

  Fixpoint nat_list_eqb (left right : list nat) : bool :=
    match left, right with
    | [], [] => true
    | x :: xs, y :: ys => Nat.eqb x y && nat_list_eqb xs ys
    | _, _ => false
    end.

  Definition string_compare
      (op : comparison) (left right : list nat) : bool :=
    match op with
    | CEq => nat_list_eqb left right
    | CNe => negb (nat_list_eqb left right)
    | _ => false
    end.

  Definition generic_value_compare
      (op : comparison) (left right : value) : bool :=
    match left, right with
    | VIntSubclass _ _ result, _ => result
    | _, VIntSubclass _ _ result => result
    | VFloatSubclass _ result, _ => result
    | _, VFloatSubclass _ result => result
    | VStringSubclass _ result, _ => result
    | _, VStringSubclass _ result => result
    | VInt x _, VInt y _ => z_compare op x y
    | VFloat x, VFloat y => float_compare op x y
    | VString x, VString y => string_compare op x y
    | _, _ => false
    end.

  (** Base-payload projection performed by a specialized comparison after a
      hypothetical exact-type-to-subclass guard relaxation.  It deliberately
      erases user-defined rich-comparison dispatch. *)
  Definition erase_comparison_override (item : value) : value :=
    match item with
    | VIntSubclass payload compact _ => VInt payload compact
    | VFloatSubclass payload _ => VFloat payload
    | VStringSubclass codepoints _ => VString codepoints
    | _ => item
    end.

  Definition finish_compare
      (s : State) (rest : list value) (result : bool) : Outcome :=
    Normal {| stack := VBool result :: rest;
              ip := S (ip s);
              exc := None;
              compare_op := compare_op s |}.

  Definition raise_without_pop (s : State) (error : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some error;
              compare_op := compare_op s |}.

  Definition generic_compare (s : State) : Outcome :=
    match stack s with
    | rhs :: lhs :: rest =>
        finish_compare s rest
          (generic_value_compare (compare_op s) lhs rhs)
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition selector_valid (kind : compare_kind) (op : comparison) : Prop :=
    match kind with
    | CString => op = CEq \/ op = CNe
    | _ => True
    end.

  Record CertifiedInput (kind : compare_kind) : Type := {
    input_state : State;
    input_selector_valid : selector_valid kind (compare_op input_state);
  }.

  Definition is_fast_value (kind : compare_kind) (item : value) : bool :=
    match kind, item with
    | CInt, VInt _ compact => compact
    | CFloat, VFloat _ => true
    | CString, VString _ => true
    | _, _ => false
    end.

  Definition is_fast_value_including_subclasses
      (kind : compare_kind) (item : value) : bool :=
    match kind, item with
    | CInt, VInt _ compact => compact
    | CInt, VIntSubclass _ compact _ => compact
    | CFloat, VFloat _ | CFloat, VFloatSubclass _ _ => true
    | CString, VString _ | CString, VStringSubclass _ _ => true
    | _, _ => false
    end.

  Definition is_exact_value_ignoring_compactness
      (kind : compare_kind) (item : value) : bool :=
    match kind, item with
    | CInt, VInt _ _ => true
    | CFloat, VFloat _ => true
    | CString, VString _ => true
    | _, _ => false
    end.

  Definition guard_compare kind (input : CertifiedInput kind) : bool :=
    match stack (input_state kind input) with
    | rhs :: lhs :: _ =>
        is_fast_value kind rhs && is_fast_value kind lhs
    | _ => false
    end.

  Definition fast_path_precondition kind
      (input : CertifiedInput kind) : Prop :=
    exists rhs lhs rest,
      stack (input_state kind input) = rhs :: lhs :: rest /\
      is_fast_value kind rhs = true /\
      is_fast_value kind lhs = true /\
      selector_valid kind (compare_op (input_state kind input)).

  Definition trusted_compare_fast kind
      (input : CertifiedInput kind) (left right : value) : bool :=
    generic_value_compare
      (compare_op (input_state kind input)) left right.

  Definition deopt {kind} (input : CertifiedInput kind) := input.

  Definition specialized_compare kind
      (input : CertifiedInput kind) : Outcome :=
    if guard_compare kind input then
      match stack (input_state kind input) with
      | rhs :: lhs :: rest =>
          finish_compare (input_state kind input) rest
            (trusted_compare_fast kind input lhs rhs)
      | _ => raise_without_pop (input_state kind input) EInternalInvariant
      end
    else Deoptimized (input_state kind input).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem compare_guard_sufficient :
    forall kind (input : CertifiedInput kind),
      guard_compare kind input = true ->
      fast_path_precondition kind input.
  Proof.
    intros kind [s Hselector] Hguard.
    destruct s as [stk pc pending op].
    destruct stk as [|rhs [|lhs rest]]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hright Hleft].
    exists rhs, lhs, rest.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem compare_refinement :
    forall kind (input : CertifiedInput kind),
      guard_compare kind input = true ->
      contextual_refinement
        (specialized_compare kind input)
        (generic_compare (input_state kind input)).
  Proof.
    intros kind input Hguard.
    destruct (compare_guard_sufficient kind input Hguard)
      as (rhs & lhs & rest & Hstack & Hright & Hleft & Hselector).
    unfold contextual_refinement, specialized_compare.
    rewrite Hguard. rewrite Hstack.
    unfold generic_compare. rewrite Hstack.
    reflexivity.
  Qed.

  Theorem compare_deopt_preservation :
    forall kind (input : CertifiedInput kind),
      guard_compare kind input = false ->
      contextual_refinement
        (generic_compare (input_state kind (deopt input)))
        (generic_compare (input_state kind input)).
  Proof. reflexivity. Qed.

  Definition dispatch kind (input : CertifiedInput kind) : Outcome :=
    match specialized_compare kind input with
    | Deoptimized _ => generic_compare (input_state kind input)
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall kind (input : CertifiedInput kind),
      dispatch kind input = generic_compare (input_state kind input).
  Proof.
    intros kind input.
    destruct (guard_compare kind input) eqn:Hguard.
    - unfold dispatch.
      pose proof (compare_refinement kind input Hguard) as Heq.
      unfold contextual_refinement in Heq.
      rewrite Heq.
      unfold generic_compare.
      destruct (stack (input_state kind input)) as [|rhs [|lhs rest]];
        reflexivity.
    - unfold dispatch, specialized_compare. rewrite Hguard. reflexivity.
  Qed.
End CPythonCompareOp.

Print Assumptions CPythonCompareOp.compare_refinement.
Print Assumptions CPythonCompareOp.dispatch_matches_generic.
