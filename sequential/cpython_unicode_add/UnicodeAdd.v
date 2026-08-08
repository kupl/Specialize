From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical semantics for CPython 3.15.0b4's exact-unicode binary-add
    specializations.  [UnicodeAddInplace] is observed after the following
    installer-certified [STORE_FAST], because its fast uop temporarily clears
    that local before [PyUnicode_Append]. *)
Module CPythonUnicodeAdd.
  Inductive UnicodeAddKind : Type :=
  | UnicodeAddPlain
  | UnicodeAddInplace.

  Inductive BinaryOparg : Type :=
  | OpAdd
  | OpInplaceAdd.

  Inductive exception : Type :=
  | EUnicodeConcat
  | ETypeError
  | EInternalInvariant.

  Inductive value : Type :=
  | VExactUnicode (characters : list nat)
  | VUnicodeSubclass
      (raw_characters : list nat) (generic_result_marker : nat)
  | VMarker (identity : nat)
  | VNull.

  Record State : Type := {
    stack : list value;
    target_local : value;
    target_aliases_left : bool;
    next_is_store_fast : bool;
    binary_oparg : BinaryOparg;
    ip : nat;
    exc : option exception;
    concat_fails : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Inductive BinaryResult : Type :=
  | Produced (result : value)
  | Failed (error : exception).

  Definition exact_unicode (v : value) : bool :=
    match v with
    | VExactUnicode _ => true
    | _ => false
    end.

  Definition generic_result
      (s : State) (left right : value) : BinaryResult :=
    match left, right with
    | VExactUnicode lhs, VExactUnicode rhs =>
        if concat_fails s
        then Failed EUnicodeConcat
        else Produced (VExactUnicode (lhs ++ rhs))
    | VUnicodeSubclass _ marker, _ => Produced (VMarker marker)
    | _, VUnicodeSubclass _ marker => Produced (VMarker marker)
    | _, _ => Failed ETypeError
    end.

  Definition raise_error (s : State) (error : exception) : Outcome :=
    Raised
      {| stack := stack s;
         target_local := target_local s;
         target_aliases_left := target_aliases_left s;
         next_is_store_fast := next_is_store_fast s;
         binary_oparg := binary_oparg s;
         ip := ip s;
         exc := Some error;
         concat_fails := concat_fails s |}.

  Definition finish
      (kind : UnicodeAddKind) (s : State) (rest : list value)
      (result : value) : Outcome :=
    match kind with
    | UnicodeAddPlain =>
        Normal
          {| stack := result :: rest;
             target_local := target_local s;
             target_aliases_left := target_aliases_left s;
             next_is_store_fast := next_is_store_fast s;
             binary_oparg := binary_oparg s;
             ip := S (ip s);
             exc := None;
             concat_fails := concat_fails s |}
    | UnicodeAddInplace =>
        (** The specialized uop clears [target_local], leaves [result] on the
            stack, and then the source-certified [STORE_FAST] consumes it. *)
        Normal
          {| stack := rest;
             target_local := result;
             target_aliases_left := false;
             next_is_store_fast := false;
             binary_oparg := binary_oparg s;
             ip := S (S (ip s));
             exc := None;
             concat_fails := concat_fails s |}
    end.

  Definition apply_result
      (kind : UnicodeAddKind) (s : State) (rest : list value)
      (result : BinaryResult) : Outcome :=
    match result with
    | Produced value => finish kind s rest value
    | Failed error => raise_error s error
    end.

  Definition generic_binary_add
      (kind : UnicodeAddKind) (s : State) : Outcome :=
    match stack s with
    | rhs_value :: lhs_value :: rest =>
        apply_result kind s rest (generic_result s lhs_value rhs_value)
    | _ => raise_error s EInternalInvariant
    end.

  Definition runtime_guard (kind : UnicodeAddKind) (s : State) : bool :=
    match stack s with
    | rhs_value :: lhs_value :: _ =>
        exact_unicode lhs_value && exact_unicode rhs_value &&
          match kind with
          | UnicodeAddPlain => true
          | UnicodeAddInplace => target_aliases_left s
          end
    | _ => false
    end.

  Definition installation_precondition
      (kind : UnicodeAddKind) (s : State) : Prop :=
    match kind with
    | UnicodeAddPlain => True
    | UnicodeAddInplace => next_is_store_fast s = true
    end.

  Definition fast_path_precondition
      (kind : UnicodeAddKind) (s : State) : Prop :=
    exists lhs rhs rest,
      stack s = VExactUnicode rhs :: VExactUnicode lhs :: rest /\
      match kind with
      | UnicodeAddPlain => True
      | UnicodeAddInplace =>
          target_aliases_left s = true /\ next_is_store_fast s = true
      end.

  Definition direct_result (s : State) (left right : value) : BinaryResult :=
    match left, right with
    | VExactUnicode lhs, VExactUnicode rhs =>
        if concat_fails s
        then Failed EUnicodeConcat
        else Produced (VExactUnicode (lhs ++ rhs))
    | _, _ => Failed EInternalInvariant
    end.

  Definition fast_step (kind : UnicodeAddKind) (s : State) : Outcome :=
    match stack s with
    | rhs_value :: lhs_value :: rest =>
        apply_result kind s rest (direct_result s lhs_value rhs_value)
    | _ => raise_error s EInternalInvariant
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_unicode_add
      (kind : UnicodeAddKind) (s : State) : Outcome :=
    if runtime_guard kind s
    then fast_step kind s
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem unicode_add_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      runtime_guard kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk local alias next arg pc pending failure] Hinstall Hguard.
    destruct kind.
    - destruct stk as [|rhs_value [|lhs_value rest]];
        simpl in Hguard |- *; try discriminate.
      destruct lhs_value; try discriminate.
      destruct rhs_value; try discriminate.
      repeat eexists; reflexivity.
    - destruct stk as [|rhs_value [|lhs_value rest]];
        simpl in Hguard |- *; try discriminate.
      destruct lhs_value; try discriminate.
      destruct rhs_value; try discriminate.
      cbn in Hinstall, Hguard |- *.
      repeat eexists; intuition.
  Qed.

  Theorem unicode_add_refinement :
    forall kind s,
      installation_precondition kind s ->
      runtime_guard kind s = true ->
      contextual_refinement
        (specialized_unicode_add kind s)
        (generic_binary_add kind s).
  Proof.
    intros kind [stk local alias next arg pc pending failure] Hinstall Hguard.
    unfold contextual_refinement, specialized_unicode_add.
    rewrite Hguard.
    destruct kind.
    - destruct stk as [|rhs_value [|lhs_value rest]];
        simpl in Hguard |- *; try discriminate.
      destruct lhs_value; try discriminate.
      destruct rhs_value; try discriminate.
      destruct failure; reflexivity.
    - destruct stk as [|rhs_value [|lhs_value rest]];
        simpl in Hguard |- *; try discriminate.
      destruct lhs_value; try discriminate.
      destruct rhs_value; try discriminate.
      destruct failure; reflexivity.
  Qed.

  Theorem unicode_add_deopt_preservation :
    forall kind s,
      runtime_guard kind s = false ->
      contextual_refinement
        (generic_binary_add kind (deopt s))
        (generic_binary_add kind s).
  Proof. reflexivity. Qed.

  Definition dispatch_unicode_add
      (kind : UnicodeAddKind) (s : State) : Outcome :=
    if runtime_guard kind s
    then specialized_unicode_add kind s
    else generic_binary_add kind (deopt s).

  Theorem dispatch_unicode_add_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_unicode_add kind s)
        (generic_binary_add kind s).
  Proof.
    intros kind s Hinstall. unfold dispatch_unicode_add.
    destruct (runtime_guard kind s) eqn:Hguard.
    - apply unicode_add_refinement; assumption.
    - apply unicode_add_deopt_preservation. exact Hguard.
  Qed.

  Definition weakened_subclass_guard (s : State) : bool :=
    match stack s with
    | VExactUnicode _ :: (VExactUnicode _ | VUnicodeSubclass _ _) :: _ => true
    | _ => false
    end.

  Definition weakened_fast_step (s : State) : Outcome :=
    match stack s with
    | VExactUnicode rhs :: VUnicodeSubclass raw _ :: rest =>
        finish UnicodeAddPlain s rest (VExactUnicode (raw ++ rhs))
    | _ => fast_step UnicodeAddPlain s
    end.

  Definition subclass_counterexample : State :=
    {| stack :=
         [VExactUnicode [2]; VUnicodeSubclass [1] 99];
       target_local := VNull;
       target_aliases_left := false;
       next_is_store_fast := false;
       binary_oparg := OpAdd;
       ip := 10;
       exc := None;
       concat_fails := false |}.

  Example weakened_unicode_subclass_guard_is_unsound :
    runtime_guard UnicodeAddPlain subclass_counterexample = false /\
    weakened_subclass_guard subclass_counterexample = true /\
    ~ contextual_refinement
        (weakened_fast_step subclass_counterexample)
        (generic_binary_add UnicodeAddPlain subclass_counterexample).
  Proof. cbv. intuition discriminate. Qed.
End CPythonUnicodeAdd.

Print Assumptions CPythonUnicodeAdd.unicode_add_guard_sufficient.
Print Assumptions CPythonUnicodeAdd.unicode_add_refinement.
Print Assumptions CPythonUnicodeAdd.unicode_add_deopt_preservation.
Print Assumptions CPythonUnicodeAdd.dispatch_unicode_add_matches_generic.
Print Assumptions CPythonUnicodeAdd.weakened_unicode_subclass_guard_is_unsound.
