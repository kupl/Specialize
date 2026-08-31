From Stdlib Require Import List.
From compcert Require Import Coqlib AST Ctypes Cop Clight Clightdefs
  ClightBigstep Events Memory Values Maps.
From CRISCompCert Require Export CompCertIdenticalActionObservation.

Import ListNotations.
Import Clightdefs.ClightNotations.
Local Open Scope clight_scope.

(** A relation-only proof boundary for binary C wrappers.  It deliberately
    does not say what the shared implementation leaf computes.  The fast and
    guard-selected generic paths are equivalent because both execute this
    same leaf with the same two object pointers and expose the same return
    value, trace, and final memory. *)
Record shared_leaf_descriptor : Type := {
  sld_object_struct : ident;
  sld_long_struct : ident;
  sld_left : ident;
  sld_right : ident;
  sld_result : ident;
  sld_leaf : ident;
}.

Definition sld_object_pointer (d : shared_leaf_descriptor) : type :=
  tptr (Tstruct (sld_object_struct d) noattr).

Definition sld_long_pointer (d : shared_leaf_descriptor) : type :=
  tptr (Tstruct (sld_long_struct d) noattr).

Definition sld_leaf_type (d : shared_leaf_descriptor) : type :=
  Tfunction [sld_long_pointer d; sld_long_pointer d]
    (sld_long_pointer d) cc_default.

Definition sld_fast_arguments (d : shared_leaf_descriptor) : list expr :=
  [Etempvar (sld_left d) (sld_long_pointer d);
   Etempvar (sld_right d) (sld_long_pointer d)].

Definition sld_generic_arguments (d : shared_leaf_descriptor) : list expr :=
  [Ecast (Etempvar (sld_left d) (sld_object_pointer d))
     (sld_long_pointer d);
   Ecast (Etempvar (sld_right d) (sld_object_pointer d))
     (sld_long_pointer d)].

Definition sld_call
    (d : shared_leaf_descriptor) (arguments : list expr) : statement :=
  Scall (Some (sld_result d))
    (Evar (sld_leaf d) (sld_leaf_type d)) arguments.

Definition sld_return (d : shared_leaf_descriptor) : statement :=
  Sreturn (Some
    (Ecast (Etempvar (sld_result d) (sld_long_pointer d))
      (sld_object_pointer d))).

Definition sld_fast_body (d : shared_leaf_descriptor) : statement :=
  Ssequence (sld_call d (sld_fast_arguments d)) (sld_return d).

Definition sld_generic_body (d : shared_leaf_descriptor) : statement :=
  Ssequence (sld_call d (sld_generic_arguments d)) (sld_return d).

Definition sld_fast_function (d : shared_leaf_descriptor) : function :=
  {| fn_return := sld_object_pointer d;
     fn_callconv := cc_default;
     fn_params :=
       [(sld_left d, sld_long_pointer d);
        (sld_right d, sld_long_pointer d)];
     fn_vars := [];
     fn_temps := [(sld_result d, sld_long_pointer d)];
     fn_body := sld_fast_body d |}.

Definition sld_generic_function (d : shared_leaf_descriptor) : function :=
  {| fn_return := sld_object_pointer d;
     fn_callconv := cc_default;
     fn_params :=
       [(sld_left d, sld_object_pointer d);
        (sld_right d, sld_object_pointer d)];
     fn_vars := [];
     fn_temps := [(sld_result d, sld_long_pointer d)];
     fn_body := sld_generic_body d |}.

Section SharedLeafExecution.
  Variable function_entry :
    genv -> function -> list Values.val -> Memory.Mem.mem ->
    env -> temp_env -> Memory.Mem.mem -> Prop.
  Variable ge : genv.

  Lemma eval_lvalue_tempvar_absurd_shared_leaf :
    forall e le m identifier ty block offset bitfield,
      ~ Clight.eval_lvalue ge e le m
          (Etempvar identifier ty) block offset bitfield.
  Proof. intros e le m identifier ty block offset bitfield Heval; inv Heval. Qed.

  Lemma eval_tempvar_inv_shared_leaf :
    forall e le m identifier ty value,
      Clight.eval_expr ge e le m (Etempvar identifier ty) value ->
      Maps.PTree.get identifier le = Some value.
  Proof.
    intros e le m identifier ty value Heval.
    inversion Heval; subst; try congruence.
    exfalso. eapply eval_lvalue_tempvar_absurd_shared_leaf; eauto.
  Qed.

  Lemma eval_lvalue_cast_absurd_shared_leaf :
    forall e le m expression ty block offset bitfield,
      ~ Clight.eval_lvalue ge e le m
          (Ecast expression ty) block offset bitfield.
  Proof. intros e le m expression ty block offset bitfield Heval; inv Heval. Qed.

  Lemma eval_pointer_cast_tempvar_inv_shared_leaf :
    forall e le m identifier from_struct to_struct block offset value,
      Maps.PTree.get identifier le = Some (Values.Vptr block offset) ->
      Clight.eval_expr ge e le m
        (Ecast
          (Etempvar identifier (tptr (Tstruct from_struct noattr)))
          (tptr (Tstruct to_struct noattr))) value ->
      value = Values.Vptr block offset.
  Proof.
    intros e le m identifier from_struct to_struct block offset value
      Hlookup Heval.
    inversion Heval; subst.
    match goal with
    | Hinner : Clight.eval_expr _ _ _ _
        (Etempvar identifier _) ?inner |- _ =>
        pose proof (eval_tempvar_inv_shared_leaf
          _ _ _ _ _ _ Hinner) as Hinner_lookup;
        assert (inner = Values.Vptr block offset) by congruence;
        subst inner
    end.
    match goal with
    | Hcast : sem_cast (Values.Vptr block offset) _ _ _ = Some value |- _ =>
        cbn in Hcast; inversion Hcast; reflexivity
    end.
    all: exfalso; eapply eval_lvalue_cast_absurd_shared_leaf; eauto.
  Qed.

  Lemma eval_fast_arguments_inv :
    forall d e le m left_block left_offset right_block right_offset values,
      Maps.PTree.get (sld_left d) le =
        Some (Values.Vptr left_block left_offset) ->
      Maps.PTree.get (sld_right d) le =
        Some (Values.Vptr right_block right_offset) ->
      Clight.eval_exprlist ge e le m
        (sld_fast_arguments d)
        [sld_long_pointer d; sld_long_pointer d] values ->
      values =
        [Values.Vptr left_block left_offset;
         Values.Vptr right_block right_offset].
  Proof.
    intros d e le m left_block left_offset right_block right_offset values
      Hleft Hright Hargs.
    unfold sld_fast_arguments in Hargs.
    inversion Hargs as
      [| first rest first_ty rest_tys first_value first_cast rest_values
          Hfirst Hfirst_cast Hrest]; subst.
    pose proof (eval_tempvar_inv_shared_leaf
      _ _ _ _ _ _ Hfirst) as Hfirst_lookup.
    assert (first_value = Values.Vptr left_block left_offset) by congruence.
    subst first_value. cbn in Hfirst_cast. inversion Hfirst_cast; subst.
    inversion Hrest as
      [| second tail second_ty tail_tys second_value second_cast tail_values
          Hsecond Hsecond_cast Htail]; subst.
    pose proof (eval_tempvar_inv_shared_leaf
      _ _ _ _ _ _ Hsecond) as Hsecond_lookup.
    assert (second_value = Values.Vptr right_block right_offset) by congruence.
    subst second_value. cbn in Hsecond_cast. inversion Hsecond_cast; subst.
    inversion Htail. reflexivity.
  Qed.

  Lemma eval_generic_arguments_inv :
    forall d e le m left_block left_offset right_block right_offset values,
      Maps.PTree.get (sld_left d) le =
        Some (Values.Vptr left_block left_offset) ->
      Maps.PTree.get (sld_right d) le =
        Some (Values.Vptr right_block right_offset) ->
      Clight.eval_exprlist ge e le m
        (sld_generic_arguments d)
        [sld_long_pointer d; sld_long_pointer d] values ->
      values =
        [Values.Vptr left_block left_offset;
         Values.Vptr right_block right_offset].
  Proof.
    intros d e le m left_block left_offset right_block right_offset values
      Hleft Hright Hargs.
    unfold sld_generic_arguments in Hargs.
    inversion Hargs as
      [| first rest first_ty rest_tys first_value first_cast rest_values
          Hfirst Hfirst_cast Hrest]; subst.
    pose proof (eval_pointer_cast_tempvar_inv_shared_leaf
      _ _ _ _ _ _ _ _ _ Hleft Hfirst) as Hfirst_value.
    subst first_value. cbn in Hfirst_cast. inversion Hfirst_cast; subst.
    inversion Hrest as
      [| second tail second_ty tail_tys second_value second_cast tail_values
          Hsecond Hsecond_cast Htail]; subst.
    pose proof (eval_pointer_cast_tempvar_inv_shared_leaf
      _ _ _ _ _ _ _ _ _ Hright Hsecond) as Hsecond_value.
    subst second_value. cbn in Hsecond_cast. inversion Hsecond_cast; subst.
    inversion Htail. reflexivity.
  Qed.

  Lemma eval_fast_arguments :
    forall d e le m left_block left_offset right_block right_offset,
      Maps.PTree.get (sld_left d) le =
        Some (Values.Vptr left_block left_offset) ->
      Maps.PTree.get (sld_right d) le =
        Some (Values.Vptr right_block right_offset) ->
      Clight.eval_exprlist ge e le m
        (sld_fast_arguments d)
        [sld_long_pointer d; sld_long_pointer d]
        [Values.Vptr left_block left_offset;
         Values.Vptr right_block right_offset].
  Proof.
    intros d e le m left_block left_offset right_block right_offset
      Hleft Hright.
    unfold sld_fast_arguments.
    eapply Clight.eval_Econs.
    - apply Clight.eval_Etempvar. exact Hleft.
    - cbn. reflexivity.
    - eapply Clight.eval_Econs.
      + apply Clight.eval_Etempvar. exact Hright.
      + cbn. reflexivity.
      + apply Clight.eval_Enil.
  Qed.

  Lemma eval_generic_arguments :
    forall d e le m left_block left_offset right_block right_offset,
      Maps.PTree.get (sld_left d) le =
        Some (Values.Vptr left_block left_offset) ->
      Maps.PTree.get (sld_right d) le =
        Some (Values.Vptr right_block right_offset) ->
      Clight.eval_exprlist ge e le m
        (sld_generic_arguments d)
        [sld_long_pointer d; sld_long_pointer d]
        [Values.Vptr left_block left_offset;
         Values.Vptr right_block right_offset].
  Proof.
    intros d e le m left_block left_offset right_block right_offset
      Hleft Hright.
    unfold sld_generic_arguments.
    eapply Clight.eval_Econs.
    - eapply Clight.eval_Ecast.
      + apply Clight.eval_Etempvar. exact Hleft.
      + cbn. reflexivity.
    - cbn. reflexivity.
    - eapply Clight.eval_Econs.
      + eapply Clight.eval_Ecast.
        * apply Clight.eval_Etempvar. exact Hright.
        * cbn. reflexivity.
      + cbn. reflexivity.
      + apply Clight.eval_Enil.
  Qed.

  Definition sld_execution
      (body : statement) (d : shared_leaf_descriptor)
      (e : env) (le : temp_env) (m : Memory.Mem.mem)
      (left right : Values.val) (trace : Events.trace)
      (le' : temp_env) (m' : Memory.Mem.mem) (outcome : outcome) : Prop :=
    Maps.PTree.get (sld_left d) le = Some left /\
    Maps.PTree.get (sld_right d) le = Some right /\
    ClightBigstep.exec_stmt function_entry ge e le m body
      trace le' m' outcome.

  Lemma shared_leaf_call_execution_agreement :
    forall d e le m left_block left_offset right_block right_offset
      trace le' m' outcome,
      Maps.PTree.get (sld_left d) le =
        Some (Values.Vptr left_block left_offset) ->
      Maps.PTree.get (sld_right d) le =
        Some (Values.Vptr right_block right_offset) ->
      (ClightBigstep.exec_stmt function_entry ge e le m
        (sld_call d (sld_fast_arguments d)) trace le' m' outcome <->
       ClightBigstep.exec_stmt function_entry ge e le m
        (sld_call d (sld_generic_arguments d)) trace le' m' outcome).
  Proof.
    intros d e le m left_block left_offset right_block right_offset
      trace le' m' outcome Hleft Hright.
    unfold sld_call.
    split; intro Hexec; inversion Hexec; subst.
    - cbn in H2. inversion H2; subst.
      pose proof (eval_fast_arguments_inv _ _ _ _ _ _ _ _ _
        Hleft Hright H4) as Harguments. subst vargs.
      eapply ClightBigstep.exec_Scall; eauto.
      apply eval_generic_arguments; assumption.
    - cbn in H2. inversion H2; subst.
      pose proof (eval_generic_arguments_inv _ _ _ _ _ _ _ _ _
        Hleft Hright H4) as Harguments. subst vargs.
      eapply ClightBigstep.exec_Scall; eauto.
      apply eval_fast_arguments; assumption.
  Qed.

  Theorem shared_leaf_wrapper_execution_agreement :
    forall d e le m left_block left_offset right_block right_offset
      trace le' m' outcome,
      sld_execution (sld_fast_body d) d e le m
        (Values.Vptr left_block left_offset)
        (Values.Vptr right_block right_offset)
        trace le' m' outcome <->
      sld_execution (sld_generic_body d) d e le m
        (Values.Vptr left_block left_offset)
        (Values.Vptr right_block right_offset)
        trace le' m' outcome.
  Proof.
    intros d e le m left_block left_offset right_block right_offset
      trace le' m' outcome.
    unfold sld_execution, sld_fast_body, sld_generic_body.
    split; intros (Hleft & Hright & Hexec); repeat split; try assumption.
    - inversion Hexec; subst.
      + eapply ClightBigstep.exec_Sseq_1.
        * apply (proj1 (shared_leaf_call_execution_agreement
            _ _ _ _ _ _ _ _ _ _ _ _ Hleft Hright)).
          exact H4.
        * exact H9.
      + exfalso. apply H9. inversion H4. reflexivity.
    - inversion Hexec; subst.
      + eapply ClightBigstep.exec_Sseq_1.
        * apply (proj2 (shared_leaf_call_execution_agreement
            _ _ _ _ _ _ _ _ _ _ _ _ Hleft Hright)).
          exact H4.
        * exact H9.
      + exfalso. apply H9. inversion H4. reflexivity.
  Qed.
End SharedLeafExecution.

Definition shared_leaf_wrapper_contract
    (function : Clight.function) (canonical : Clight.function) : Prop :=
  function = canonical.

Record checked_shared_leaf_pair : Type := {
  cslp_descriptor : shared_leaf_descriptor;
  cslp_fast_function : function;
  cslp_generic_function : function;
  cslp_fast_shape :
    shared_leaf_wrapper_contract cslp_fast_function
      (sld_fast_function cslp_descriptor);
  cslp_generic_shape :
    shared_leaf_wrapper_contract cslp_generic_function
      (sld_generic_function cslp_descriptor);
}.

Theorem checked_shared_leaf_pair_observation_agreement :
  forall pair function_entry ge e le m
    left_block left_offset right_block right_offset trace le' m' outcome,
    sld_execution function_entry ge
      (fn_body (cslp_fast_function pair)) (cslp_descriptor pair)
      e le m (Values.Vptr left_block left_offset)
      (Values.Vptr right_block right_offset) trace le' m' outcome <->
    sld_execution function_entry ge
      (fn_body (cslp_generic_function pair)) (cslp_descriptor pair)
      e le m (Values.Vptr left_block left_offset)
      (Values.Vptr right_block right_offset) trace le' m' outcome.
Proof.
  intros pair function_entry ge e le m left_block left_offset
    right_block right_offset trace le' m' outcome.
  destruct pair as [descriptor fast generic Hfast Hgeneric].
  unfold shared_leaf_wrapper_contract in Hfast, Hgeneric.
  subst fast. subst generic. cbn.
  apply shared_leaf_wrapper_execution_agreement.
Qed.

(** Observational composition after the checked C action.  The postlude may
    implement the two source paths with different internal memory updates
    (for example, exact-integer decrefs in a different order), but it must
    expose the same selected macro observation.  This theorem is independent
    of CPython helper names and of the concrete observation type. *)
Section RelationalObservationBind.
  Variables ActionObservation MacroObservation : Type.

  Definition relational_observation_bind
      (action : ActionObservation -> Prop)
      (postlude : ActionObservation -> MacroObservation -> Prop)
      : MacroObservation -> Prop :=
    fun observation =>
      exists action_observation,
        action action_observation /\
        postlude action_observation observation.

  Theorem relational_observation_bind_congruence :
    forall fast_action generic_action fast_postlude generic_postlude,
      (forall action_observation,
        fast_action action_observation <->
        generic_action action_observation) ->
      (forall action_observation observation,
        fast_postlude action_observation observation <->
        generic_postlude action_observation observation) ->
      forall observation,
        relational_observation_bind fast_action fast_postlude observation <->
        relational_observation_bind generic_action generic_postlude observation.
  Proof.
    intros fast_action generic_action fast_postlude generic_postlude
      Haction Hpostlude observation.
    unfold relational_observation_bind.
    split; intros (action_observation & Hexec & Hpost).
    - exists action_observation. split.
      + apply (proj1 (Haction action_observation)). exact Hexec.
      + apply (proj1 (Hpostlude action_observation observation)). exact Hpost.
    - exists action_observation. split.
      + apply (proj2 (Haction action_observation)). exact Hexec.
      + apply (proj2 (Hpostlude action_observation observation)). exact Hpost.
  Qed.
End RelationalObservationBind.

(** Concrete observation boundary for the source-normalized exact-integer
    binary postlude.  A successful macro consumes its two exact-int inputs and
    exposes one stolen result.  A null result transfers to the Python error
    path after the two inputs have been made dead.  Allocator-private memory,
    refcount-update order, and specialization statistics are intentionally not
    fields of this observation. *)
Inductive exact_int_binary_macro_observation : Type :=
  | ExactIntBinarySuccess (result : Values.val)
  | ExactIntBinaryNullError.

Definition exact_int_binary_observed_input_count
    (_ : exact_int_binary_macro_observation) : nat := 2%nat.

Definition exact_int_binary_observed_output_count
    (observation : exact_int_binary_macro_observation) : nat :=
  match observation with
  | ExactIntBinarySuccess _ => 1%nat
  | ExactIntBinaryNullError => 0%nat
  end.

Inductive exact_int_binary_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> exact_int_binary_macro_observation -> Prop :=
  | exact_int_binary_postlude_success :
      forall action_observation result return_type,
        result <> Values.Vnullptr ->
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (result, return_type)) ->
        exact_int_binary_postlude outcome_of action_observation
          (ExactIntBinarySuccess result)
  | exact_int_binary_postlude_null_error :
      forall action_observation return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vnullptr, return_type)) ->
        exact_int_binary_postlude outcome_of action_observation
          ExactIntBinaryNullError.

Theorem exact_int_binary_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @exact_int_binary_postlude ActionObservation outcome_of
      action_observation observation ->
    exact_int_binary_observed_input_count observation = 2%nat /\
    match observation with
    | ExactIntBinarySuccess _ =>
        exact_int_binary_observed_output_count observation = 1%nat
    | ExactIntBinaryNullError =>
        exact_int_binary_observed_output_count observation = 0%nat
    end.
Proof.
  intros ActionObservation outcome_of action_observation observation Hpost.
  inversion Hpost; subst; cbn; auto.
Qed.

Theorem exact_int_binary_postlude_deterministic :
  forall ActionObservation outcome_of action_observation first second,
    @exact_int_binary_postlude ActionObservation outcome_of
      action_observation first ->
    @exact_int_binary_postlude ActionObservation outcome_of
      action_observation second ->
    first = second.
Proof.
  intros ActionObservation outcome_of action_observation first second
    Hfirst Hsecond.
  inversion Hfirst; inversion Hsecond; subst; try reflexivity; congruence.
Qed.

Definition generated_exact_int_binary_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : exact_int_binary_macro_observation) : Prop :=
  generated_consuming_binary_postlude_valid receipt = true /\
  exact_int_binary_postlude outcome_of action_observation observation.

Theorem generated_exact_int_binary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_exact_int_binary_postlude ActionObservation receipt outcome_of
      action_observation observation ->
    exact_int_binary_observed_input_count observation = 2%nat /\
    match observation with
    | ExactIntBinarySuccess _ =>
        exact_int_binary_observed_output_count observation = 1%nat
    | ExactIntBinaryNullError =>
        exact_int_binary_observed_output_count observation = 0%nat
    end.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (exact_int_binary_postlude_stack_shape
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

Print Assumptions shared_leaf_wrapper_execution_agreement.
Print Assumptions checked_shared_leaf_pair_observation_agreement.
Print Assumptions relational_observation_bind_congruence.
Print Assumptions exact_int_binary_postlude_stack_shape.
Print Assumptions exact_int_binary_postlude_deterministic.
Print Assumptions generated_exact_int_binary_postlude_stack_shape.
