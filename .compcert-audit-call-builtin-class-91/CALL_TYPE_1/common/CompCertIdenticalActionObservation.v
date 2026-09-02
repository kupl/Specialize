From Stdlib Require Import Bool List ZArith Lia.
From compcert Require Import Clight ClightBigstep Ctypesdefs Events Globalenvs
  Integers Memory Maps Values.

Import ListNotations.

(** A source-normalization bridge for two C actions whose checked Clight
    functions are structurally identical.  The theorem deliberately assigns
    no Python or mathematical meaning to the action.  It preserves the full
    Clight statement observation: trace, temporary environment, final memory,
    and outcome. *)
Definition identical_action_execution
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val -> Memory.Mem.mem ->
      Clight.env -> Clight.temp_env -> Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (body : Clight.statement)
    (initial_environment : Clight.env)
    (initial_temporary_environment : Clight.temp_env)
    (initial_memory : Memory.Mem.mem)
    (trace : Events.trace)
    (final_temporary_environment : Clight.temp_env)
    (final_memory : Memory.Mem.mem)
    (outcome : ClightBigstep.outcome) : Prop :=
  ClightBigstep.exec_stmt function_entry ge
    initial_environment initial_temporary_environment initial_memory body
    trace final_temporary_environment final_memory outcome.

Record checked_identical_action_pair : Type := {
  ciap_fast_function : Clight.function;
  ciap_generic_function : Clight.function;
  ciap_function_identity :
    ciap_fast_function = ciap_generic_function;
}.

Theorem checked_identical_action_pair_observation_agreement :
  forall pair function_entry ge initial_environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome,
    identical_action_execution function_entry ge
      (Clight.fn_body (ciap_fast_function pair)) initial_environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry ge
      (Clight.fn_body (ciap_generic_function pair)) initial_environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros pair function_entry ge initial_environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  destruct pair as [fast generic Hequal].
  cbn in Hequal |- *. subst generic. reflexivity.
Qed.

(** Observation boundary for a direct exact-float binary macro.  On success
    the two inputs are consumed and one result is exposed.  The source
    [ERROR_NO_POP] path exposes a null/error transfer before either input is
    popped.  Pointer identity, allocator-private state, specialization
    statistics, and refcount update order are intentionally outside this
    observation. *)
Inductive direct_float_binary_macro_observation : Type :=
  | DirectFloatBinarySuccess (result : Values.val)
  | DirectFloatBinaryNullError.

Definition direct_float_binary_observed_input_consumption
    (observation : direct_float_binary_macro_observation) : nat :=
  match observation with
  | DirectFloatBinarySuccess _ => 2%nat
  | DirectFloatBinaryNullError => 0%nat
  end.

Definition direct_float_binary_observed_output_count
    (observation : direct_float_binary_macro_observation) : nat :=
  match observation with
  | DirectFloatBinarySuccess _ => 1%nat
  | DirectFloatBinaryNullError => 0%nat
  end.

Inductive direct_float_binary_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> direct_float_binary_macro_observation -> Prop :=
  | direct_float_binary_postlude_success :
      forall action_observation result return_type,
        result <> Values.Vnullptr ->
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (result, return_type)) ->
        direct_float_binary_postlude outcome_of action_observation
          (DirectFloatBinarySuccess result)
  | direct_float_binary_postlude_null_error :
      forall action_observation return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vnullptr, return_type)) ->
        direct_float_binary_postlude outcome_of action_observation
          DirectFloatBinaryNullError.

Theorem direct_float_binary_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @direct_float_binary_postlude ActionObservation outcome_of
      action_observation observation ->
    match observation with
    | DirectFloatBinarySuccess _ =>
        direct_float_binary_observed_input_consumption observation = 2%nat /\
        direct_float_binary_observed_output_count observation = 1%nat
    | DirectFloatBinaryNullError =>
        direct_float_binary_observed_input_consumption observation = 0%nat /\
        direct_float_binary_observed_output_count observation = 0%nat
    end.
Proof. intros; inversion H; subst; cbn; auto. Qed.

(** The same retained-input action/postlude shape is shared by non-float
    binary actions such as exact-unicode concatenation.  These aliases make
    the proof capability semantic rather than tied to the first consumer's
    name; the constructors remain the concrete result/null-error witnesses. *)
Definition retained_binary_macro_observation : Type :=
  direct_float_binary_macro_observation.

Definition retained_binary_observed_input_consumption :=
  direct_float_binary_observed_input_consumption.

Definition retained_binary_observed_output_count :=
  direct_float_binary_observed_output_count.

Definition retained_binary_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> retained_binary_macro_observation -> Prop :=
  direct_float_binary_postlude outcome_of.

Theorem retained_binary_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @retained_binary_postlude ActionObservation outcome_of
      action_observation observation ->
    match observation with
    | DirectFloatBinarySuccess _ =>
        retained_binary_observed_input_consumption observation = 2%nat /\
        retained_binary_observed_output_count observation = 1%nat
    | DirectFloatBinaryNullError =>
        retained_binary_observed_input_consumption observation = 0%nat /\
        retained_binary_observed_output_count observation = 0%nat
    end.
Proof.
  intros ActionObservation outcome_of action_observation observation H.
  exact (direct_float_binary_postlude_stack_shape
    ActionObservation outcome_of action_observation observation H).
Qed.

(** Observation boundary for exact-container membership.  The opaque helper
    result has already passed through the source-checked common
    [res < 0]/[res ^ oparg]/Boolean normalization in both Clight wrappers.
    Negative results transfer to the interpreter error path before cleanup;
    every nonnegative integer is observed only as canonical false or true. *)
Inductive retained_membership_macro_observation : Type :=
  | RetainedMembershipFalse
  | RetainedMembershipTrue
  | RetainedMembershipError.

Definition retained_membership_observed_input_consumption
    (observation : retained_membership_macro_observation) : nat :=
  match observation with
  | RetainedMembershipFalse
  | RetainedMembershipTrue => 2%nat
  | RetainedMembershipError => 0%nat
  end.

Definition retained_membership_observed_output_count
    (observation : retained_membership_macro_observation) : nat :=
  match observation with
  | RetainedMembershipFalse
  | RetainedMembershipTrue => 1%nat
  | RetainedMembershipError => 0%nat
  end.

Inductive retained_membership_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> retained_membership_macro_observation -> Prop :=
  | retained_membership_postlude_false :
      forall action_observation result return_type,
        (0 <= Integers.Int.signed result)%Z ->
        Integers.Int.eq result Integers.Int.zero = true ->
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vint result, return_type)) ->
        retained_membership_postlude outcome_of action_observation
          RetainedMembershipFalse
  | retained_membership_postlude_true :
      forall action_observation result return_type,
        (0 <= Integers.Int.signed result)%Z ->
        Integers.Int.eq result Integers.Int.zero = false ->
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vint result, return_type)) ->
        retained_membership_postlude outcome_of action_observation
          RetainedMembershipTrue
  | retained_membership_postlude_error :
      forall action_observation result return_type,
        (Integers.Int.signed result < 0)%Z ->
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vint result, return_type)) ->
        retained_membership_postlude outcome_of action_observation
          RetainedMembershipError.

Theorem retained_membership_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @retained_membership_postlude ActionObservation outcome_of
      action_observation observation ->
    match observation with
    | RetainedMembershipFalse
    | RetainedMembershipTrue =>
        retained_membership_observed_input_consumption observation = 2%nat /\
        retained_membership_observed_output_count observation = 1%nat
    | RetainedMembershipError =>
        retained_membership_observed_input_consumption observation = 0%nat /\
        retained_membership_observed_output_count observation = 0%nat
    end.
Proof. intros; inversion H; subst; cbn; auto. Qed.

(** The consuming membership dialect has the same normalized C result, but
    both operands have already been closed and removed before either success
    or the interpreter error edge becomes observable. *)
Definition consuming_membership_macro_observation : Type :=
  retained_membership_macro_observation.

Definition consuming_membership_observed_input_consumption
    (_ : consuming_membership_macro_observation) : nat := 2%nat.

Definition consuming_membership_observed_output_count
    (observation : consuming_membership_macro_observation) : nat :=
  retained_membership_observed_output_count observation.

Definition consuming_membership_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> consuming_membership_macro_observation -> Prop :=
  retained_membership_postlude outcome_of.

Theorem consuming_membership_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @consuming_membership_postlude ActionObservation outcome_of
      action_observation observation ->
    consuming_membership_observed_input_consumption observation = 2%nat /\
    match observation with
    | RetainedMembershipFalse
    | RetainedMembershipTrue =>
        consuming_membership_observed_output_count observation = 1%nat
    | RetainedMembershipError =>
        consuming_membership_observed_output_count observation = 0%nat
    end.
Proof. intros; inversion H; subst; cbn; auto. Qed.

(** Observation boundary for a consuming binary action.  This covers source
    realizations in which the action consumes both operands before its error
    transfer.  A NULL result is observed only after Python error unwinding,
    so both success and failure have consumed the two input stack entries. *)
Inductive consuming_binary_macro_observation : Type :=
  | ConsumingBinarySuccess (result : Values.val)
  | ConsumingBinaryNullError.

Definition consuming_binary_observed_input_consumption
    (_ : consuming_binary_macro_observation) : nat := 2%nat.

Definition consuming_binary_observed_output_count
    (observation : consuming_binary_macro_observation) : nat :=
  match observation with
  | ConsumingBinarySuccess _ => 1%nat
  | ConsumingBinaryNullError => 0%nat
  end.

Inductive consuming_binary_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> consuming_binary_macro_observation -> Prop :=
  | consuming_binary_postlude_success :
      forall action_observation result return_type,
        result <> Values.Vnullptr ->
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (result, return_type)) ->
        consuming_binary_postlude outcome_of action_observation
          (ConsumingBinarySuccess result)
  | consuming_binary_postlude_null_error :
      forall action_observation return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vnullptr, return_type)) ->
        consuming_binary_postlude outcome_of action_observation
          ConsumingBinaryNullError.

Theorem consuming_binary_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @consuming_binary_postlude ActionObservation outcome_of
      action_observation observation ->
    consuming_binary_observed_input_consumption observation = 2%nat /\
    match observation with
    | ConsumingBinarySuccess _ =>
        consuming_binary_observed_output_count observation = 1%nat
    | ConsumingBinaryNullError =>
        consuming_binary_observed_output_count observation = 0%nat
    end.
Proof. intros; inversion H; subst; cbn; auto. Qed.

(** Typed receipt emitted from the observable suffix of the generated Tier-1
    C targets.  This is intentionally a shape certificate, not a denotation
    of the opaque action helper.  The content-addressed C bindings live in the
    extraction receipt; the fields below are the small facts used by Rocq. *)
Inductive generated_binary_cleanup_realization : Type :=
  | GeneratedActionConsumesTwo
  | GeneratedActionHelperConsumesTwo
  | GeneratedPostActionConsumesTwo.

Inductive generated_binary_error_transfer : Type :=
  | GeneratedNoActionErrorTransfer
  | GeneratedInterpreterErrorUnwind
  | GeneratedPopTwoThenInterpreterErrorUnwind
  | GeneratedActionPopTwoBeforeInterpreterErrorUnwind.

Record generated_binary_postlude_receipt : Type := {
  gbpr_fast_cleanup : generated_binary_cleanup_realization;
  gbpr_generic_cleanup : generated_binary_cleanup_realization;
  gbpr_fast_error : generated_binary_error_transfer;
  gbpr_generic_error : generated_binary_error_transfer;
  gbpr_fast_cleanup_call_count : nat;
  gbpr_generic_cleanup_call_count : nat;
  gbpr_fast_result_store_offset : Z;
  gbpr_generic_result_store_offset : Z;
  gbpr_fast_success_stack_delta : Z;
  gbpr_generic_success_stack_delta : Z;
}.

Definition generated_binary_fast_cleanup_count_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  match gbpr_fast_cleanup receipt with
  | GeneratedActionHelperConsumesTwo =>
      Nat.eqb (gbpr_fast_cleanup_call_count receipt) 0
  | _ => Nat.eqb (gbpr_fast_cleanup_call_count receipt) 2
  end.

Definition generated_binary_common_shape_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  generated_binary_fast_cleanup_count_valid receipt &&
  Nat.eqb (gbpr_generic_cleanup_call_count receipt) 2 &&
  Z.eqb (gbpr_fast_result_store_offset receipt) (-2) &&
  Z.eqb (gbpr_generic_result_store_offset receipt) (-2) &&
  Z.eqb (gbpr_fast_success_stack_delta receipt) (-1) &&
  Z.eqb (gbpr_generic_success_stack_delta receipt) (-1).

Definition generated_retained_binary_postlude_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  match gbpr_fast_cleanup receipt,
      gbpr_fast_error receipt, gbpr_generic_error receipt with
  | GeneratedPostActionConsumesTwo,
      GeneratedInterpreterErrorUnwind, GeneratedInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | _, _, _ => false
  end.

(** Some guarded fast actions are total on the selected source domain and
    therefore have no generated error jump.  Their generic parent still has
    the ordinary interpreter error edge outside that domain. *)
Definition generated_success_only_retained_binary_postlude_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  match gbpr_fast_cleanup receipt,
      gbpr_fast_error receipt, gbpr_generic_error receipt with
  | GeneratedPostActionConsumesTwo,
      GeneratedNoActionErrorTransfer, GeneratedInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | _, _, _ => false
  end.

(** A retained specialized action can be total on its guard while the generic
    action closes both inputs before either of several shared error transfers.
    Only the common success observation is composed by this profile; the
    generic error edge remains represented in the source receipt. *)
Definition generated_success_only_mixed_binary_postlude_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  match gbpr_fast_cleanup receipt, gbpr_generic_cleanup receipt,
      gbpr_fast_error receipt, gbpr_generic_error receipt with
  | GeneratedPostActionConsumesTwo, GeneratedActionConsumesTwo,
      GeneratedNoActionErrorTransfer,
      GeneratedActionPopTwoBeforeInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | _, _, _, _ => false
  end.

Definition generated_consuming_binary_postlude_valid
    (receipt : generated_binary_postlude_receipt) : bool :=
  match gbpr_fast_cleanup receipt,
      gbpr_fast_error receipt, gbpr_generic_error receipt with
  | GeneratedActionConsumesTwo,
      GeneratedPopTwoThenInterpreterErrorUnwind,
      GeneratedInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | GeneratedActionHelperConsumesTwo,
      GeneratedPopTwoThenInterpreterErrorUnwind,
      GeneratedInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | GeneratedActionConsumesTwo,
      GeneratedActionPopTwoBeforeInterpreterErrorUnwind,
      GeneratedActionPopTwoBeforeInterpreterErrorUnwind =>
      generated_binary_common_shape_valid receipt
  | _, _, _ => false
  end.

Definition generated_retained_binary_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : retained_binary_macro_observation) : Prop :=
  generated_retained_binary_postlude_valid receipt = true /\
  retained_binary_postlude outcome_of action_observation observation.

(** The guard-selected indexed-cell quotient admits only a non-NULL success.
    A NULL return is not a reachable observation of a valid exact tuple, so it
    is excluded instead of fabricating an error edge for the fast target. *)
Inductive retained_binary_success_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> retained_binary_macro_observation -> Prop :=
  | retained_binary_success_postlude_intro :
      forall action_observation result return_type,
        result <> Values.Vnullptr ->
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (result, return_type)) ->
        retained_binary_success_postlude outcome_of action_observation
          (DirectFloatBinarySuccess result).

Definition generated_success_only_retained_binary_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : retained_binary_macro_observation) : Prop :=
  generated_success_only_retained_binary_postlude_valid receipt = true /\
  retained_binary_success_postlude outcome_of action_observation observation.

Definition generated_success_only_mixed_binary_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : retained_binary_macro_observation) : Prop :=
  generated_success_only_mixed_binary_postlude_valid receipt = true /\
  retained_binary_success_postlude outcome_of action_observation observation.

Definition generated_consuming_binary_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : consuming_binary_macro_observation) : Prop :=
  generated_consuming_binary_postlude_valid receipt = true /\
  consuming_binary_postlude outcome_of action_observation observation.

Theorem generated_retained_binary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_retained_binary_postlude ActionObservation receipt outcome_of
      action_observation observation ->
    match observation with
    | DirectFloatBinarySuccess _ =>
        retained_binary_observed_input_consumption observation = 2%nat /\
        retained_binary_observed_output_count observation = 1%nat
    | DirectFloatBinaryNullError =>
        retained_binary_observed_input_consumption observation = 0%nat /\
        retained_binary_observed_output_count observation = 0%nat
    end.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (retained_binary_postlude_stack_shape
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

Theorem generated_success_only_retained_binary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_success_only_retained_binary_postlude ActionObservation
      receipt outcome_of action_observation observation ->
    retained_binary_observed_input_consumption observation = 2%nat /\
    retained_binary_observed_output_count observation = 1%nat.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  inversion Hpostlude; subst; cbn; auto.
Qed.

Theorem generated_success_only_mixed_binary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_success_only_mixed_binary_postlude ActionObservation
      receipt outcome_of action_observation observation ->
    retained_binary_observed_input_consumption observation = 2%nat /\
    retained_binary_observed_output_count observation = 1%nat.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  inversion Hpostlude; subst; cbn; auto.
Qed.

Definition generated_retained_membership_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : retained_membership_macro_observation) : Prop :=
  generated_retained_binary_postlude_valid receipt = true /\
  retained_membership_postlude outcome_of action_observation observation.

Theorem generated_retained_membership_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_retained_membership_postlude ActionObservation receipt
      outcome_of action_observation observation ->
    match observation with
    | RetainedMembershipFalse
    | RetainedMembershipTrue =>
        retained_membership_observed_input_consumption observation = 2%nat /\
        retained_membership_observed_output_count observation = 1%nat
    | RetainedMembershipError =>
        retained_membership_observed_input_consumption observation = 0%nat /\
        retained_membership_observed_output_count observation = 0%nat
    end.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (retained_membership_postlude_stack_shape
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

Definition generated_consuming_membership_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : consuming_membership_macro_observation) : Prop :=
  generated_consuming_binary_postlude_valid receipt = true /\
  consuming_membership_postlude outcome_of action_observation observation.

Theorem generated_consuming_membership_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_consuming_membership_postlude ActionObservation receipt
      outcome_of action_observation observation ->
    consuming_membership_observed_input_consumption observation = 2%nat /\
    match observation with
    | RetainedMembershipFalse
    | RetainedMembershipTrue =>
        consuming_membership_observed_output_count observation = 1%nat
    | RetainedMembershipError =>
        consuming_membership_observed_output_count observation = 0%nat
    end.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (consuming_membership_postlude_stack_shape
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

Theorem generated_consuming_binary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_consuming_binary_postlude ActionObservation receipt outcome_of
      action_observation observation ->
    consuming_binary_observed_input_consumption observation = 2%nat /\
    match observation with
    | ConsumingBinarySuccess _ =>
        consuming_binary_observed_output_count observation = 1%nat
    | ConsumingBinaryNullError =>
        consuming_binary_observed_output_count observation = 0%nat
    end.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (consuming_binary_postlude_stack_shape
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

(** Observation boundary for an exact-value truth action.  Both the retained
    specialized realization followed by cleanup and the consuming generic
    realization replace one input with one canonical boolean result.  The
    underlying zero-test leaf remains opaque; only the returned C truth bit is
    observed. *)
Inductive unary_truth_macro_observation : Type :=
  | UnaryTruthFalse
  | UnaryTruthTrue.

Definition unary_truth_observed_input_consumption
    (_ : unary_truth_macro_observation) : nat := 1%nat.

Definition unary_truth_observed_output_count
    (_ : unary_truth_macro_observation) : nat := 1%nat.

Inductive unary_truth_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation -> unary_truth_macro_observation -> Prop :=
  | unary_truth_postlude_false :
      forall action_observation return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vint Integers.Int.zero, return_type)) ->
        unary_truth_postlude outcome_of action_observation UnaryTruthFalse
  | unary_truth_postlude_true :
      forall action_observation return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return
            (Some (Values.Vint Integers.Int.one, return_type)) ->
        unary_truth_postlude outcome_of action_observation UnaryTruthTrue.

Theorem unary_truth_postlude_stack_shape :
  forall ActionObservation outcome_of action_observation observation,
    @unary_truth_postlude ActionObservation outcome_of
      action_observation observation ->
    unary_truth_observed_input_consumption observation = 1%nat /\
    unary_truth_observed_output_count observation = 1%nat.
Proof. intros; split; reflexivity. Qed.

(** Typed receipt emitted from the actual generated Tier-1 unary TARGETs.
    The result realization differs across CPython revisions, but each accepted
    form is a logical 1-to-1 stack replacement.  The fast guard must transfer
    to the generic target before the action; only that selected generic action
    is represented here. *)
Inductive generated_unary_result_realization : Type :=
  | GeneratedUnaryPreservesInput
  | GeneratedUnaryStoresCurrentSlot
  | GeneratedUnaryPopPushResult.

Inductive generated_unary_cleanup_realization : Type :=
  | GeneratedUnaryNoCleanupInputPreserved
  | GeneratedUnaryNoCleanupGuardedImmortalSingleton
  | GeneratedUnaryActionCleanupCall
  | GeneratedUnaryPostActionCleanupCall.

Inductive generated_unary_error_transfer : Type :=
  | GeneratedUnaryNoActionError
  | GeneratedUnaryInterpreterErrorUnwind.

Record generated_unary_postlude_receipt : Type := {
  gupr_fast_result : generated_unary_result_realization;
  gupr_generic_result : generated_unary_result_realization;
  gupr_fast_cleanup : generated_unary_cleanup_realization;
  gupr_generic_cleanup : generated_unary_cleanup_realization;
  gupr_fast_error : generated_unary_error_transfer;
  gupr_generic_error : generated_unary_error_transfer;
  gupr_fast_cleanup_call_count : nat;
  gupr_generic_cleanup_call_count : nat;
  gupr_fast_result_store_offset : option Z;
  gupr_generic_result_store_offset : option Z;
  gupr_fast_success_stack_delta : Z;
  gupr_generic_success_stack_delta : Z;
  gupr_fast_guard_deopt_before_action : bool;
}.

Definition generated_unary_result_shape_valid
    (realization : generated_unary_result_realization)
    (store_offset : option Z) : bool :=
  match realization, store_offset with
  | GeneratedUnaryPreservesInput, None => true
  | GeneratedUnaryStoresCurrentSlot, Some offset => Z.eqb offset (-1)
  | GeneratedUnaryPopPushResult, Some offset => Z.eqb offset 0
  | _, _ => false
  end.

Definition generated_unary_cleanup_shape_valid
    (realization : generated_unary_cleanup_realization)
    (call_count : nat) : bool :=
  match realization with
  | GeneratedUnaryNoCleanupInputPreserved
  | GeneratedUnaryNoCleanupGuardedImmortalSingleton =>
      Nat.eqb call_count 0
  | GeneratedUnaryActionCleanupCall
  | GeneratedUnaryPostActionCleanupCall => Nat.eqb call_count 1
  end.

Definition generated_unary_truth_postlude_valid
    (receipt : generated_unary_postlude_receipt) : bool :=
  generated_unary_result_shape_valid
    (gupr_fast_result receipt) (gupr_fast_result_store_offset receipt) &&
  generated_unary_result_shape_valid
    (gupr_generic_result receipt)
    (gupr_generic_result_store_offset receipt) &&
  generated_unary_cleanup_shape_valid
    (gupr_fast_cleanup receipt) (gupr_fast_cleanup_call_count receipt) &&
  generated_unary_cleanup_shape_valid
    (gupr_generic_cleanup receipt)
    (gupr_generic_cleanup_call_count receipt) &&
  match gupr_fast_error receipt,
      gupr_generic_error receipt,
      gupr_generic_result receipt,
      gupr_generic_cleanup receipt with
  | GeneratedUnaryNoActionError,
      GeneratedUnaryInterpreterErrorUnwind,
      GeneratedUnaryPopPushResult,
      GeneratedUnaryActionCleanupCall =>
      Z.eqb (gupr_fast_success_stack_delta receipt) 0 &&
      Z.eqb (gupr_generic_success_stack_delta receipt) 0 &&
      gupr_fast_guard_deopt_before_action receipt
  | _, _, _, _ => false
  end.

Definition generated_unary_postlude
    {ActionObservation MacroObservation : Type}
    (receipt : generated_unary_postlude_receipt)
    (postlude : ActionObservation -> MacroObservation -> Prop)
    (action_observation : ActionObservation)
    (observation : MacroObservation) : Prop :=
  generated_unary_truth_postlude_valid receipt = true /\
  postlude action_observation observation.

Theorem generated_unary_postlude_agreement :
  forall ActionObservation MacroObservation receipt
    (fast_postlude generic_postlude :
      ActionObservation -> MacroObservation -> Prop),
    (forall action_observation observation,
      fast_postlude action_observation observation <->
      generic_postlude action_observation observation) ->
    forall action_observation observation,
      @generated_unary_postlude ActionObservation MacroObservation
        receipt fast_postlude action_observation observation <->
      @generated_unary_postlude ActionObservation MacroObservation
        receipt generic_postlude action_observation observation.
Proof.
  intros ActionObservation MacroObservation receipt
    fast_postlude generic_postlude Hagreement
    action_observation observation.
  unfold generated_unary_postlude.
  split; intros (Hvalid & Hpostlude); split; try exact Hvalid.
  - apply (proj1 (Hagreement action_observation observation)); assumption.
  - apply (proj2 (Hagreement action_observation observation)); assumption.
Qed.

Theorem generated_unary_postlude_stack_shape :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_unary_postlude ActionObservation
      unary_truth_macro_observation receipt
      (unary_truth_postlude outcome_of) action_observation observation ->
    unary_truth_observed_input_consumption observation = 1%nat /\
    unary_truth_observed_output_count observation = 1%nat.
Proof. intros; split; reflexivity. Qed.

(** Relational sequencing is kept generic: equal action-observation sets and
    equal postlude observations compose to equal macro observations. *)
Definition identical_action_observation_bind
    {ActionObservation MacroObservation : Type}
    (action : ActionObservation -> Prop)
    (postlude : ActionObservation -> MacroObservation -> Prop)
    : MacroObservation -> Prop :=
  fun observation =>
    exists action_observation,
      action action_observation /\ postlude action_observation observation.

Theorem identical_action_observation_bind_congruence :
  forall ActionObservation MacroObservation
    (fast_action generic_action : ActionObservation -> Prop)
    (postlude : ActionObservation -> MacroObservation -> Prop),
    (forall action_observation,
      fast_action action_observation <-> generic_action action_observation) ->
    forall observation,
      identical_action_observation_bind fast_action postlude observation <->
      identical_action_observation_bind generic_action postlude observation.
Proof.
  intros ActionObservation MacroObservation fast_action generic_action
    postlude Hagreement observation.
  unfold identical_action_observation_bind.
  split; intros (action_observation & Haction & Hpostlude).
  - exists action_observation. split.
    + apply (proj1 (Hagreement action_observation)); assumption.
    + assumption.
  - exists action_observation. split.
    + apply (proj2 (Hagreement action_observation)); assumption.
    + assumption.
Qed.

(** A representation capability for runtime measures such as container
    lengths.  It does not assign meaning to a named CPython helper: a checked
    source reader supplies a signed C value, while the logical state relates
    that value to an arbitrary natural number. *)
Definition natural_measure_representation
    {ActionObservation : Type}
    (measure_of : ActionObservation -> option Z)
    (action_observation : ActionObservation) : Prop :=
  exists logical_measure,
    measure_of action_observation = Some (Z.of_nat logical_measure).

Definition unary_truth_observation_of_bool
    (truth : bool) : unary_truth_macro_observation :=
  if truth then UnaryTruthTrue else UnaryTruthFalse.

(** The fast source uses C truthiness of the measure ([measure != 0]); the
    guard-selected generic path accepts a positive result ([measure > 0]) and
    reserves negative results for an exception.  Once the source value is the
    representation of a [nat], these two postludes agree. *)
Definition fast_natural_measure_postlude
    {ActionObservation : Type}
    (measure_of : ActionObservation -> option Z)
    (action_observation : ActionObservation)
    (observation : unary_truth_macro_observation) : Prop :=
  exists logical_measure,
    measure_of action_observation = Some (Z.of_nat logical_measure) /\
    observation = unary_truth_observation_of_bool
      (negb (Nat.eqb logical_measure 0)).

Definition generic_natural_measure_postlude
    {ActionObservation : Type}
    (measure_of : ActionObservation -> option Z)
    (action_observation : ActionObservation)
    (observation : unary_truth_macro_observation) : Prop :=
  exists logical_measure,
    measure_of action_observation = Some (Z.of_nat logical_measure) /\
    observation = unary_truth_observation_of_bool
      (Nat.ltb 0 logical_measure).

Lemma natural_measure_truth_agreement :
  forall logical_measure,
    negb (Nat.eqb logical_measure 0) = Nat.ltb 0 logical_measure.
Proof. destruct logical_measure; reflexivity. Qed.

Theorem natural_measure_postlude_agreement :
  forall ActionObservation measure_of action_observation observation,
    @fast_natural_measure_postlude ActionObservation measure_of
      action_observation observation <->
    @generic_natural_measure_postlude ActionObservation measure_of
      action_observation observation.
Proof.
  intros ActionObservation measure_of action_observation observation.
  unfold fast_natural_measure_postlude,
    generic_natural_measure_postlude.
  split; intros (logical_measure & Hmeasure & Hobservation).
  - exists logical_measure. split; [assumption |].
    rewrite <- natural_measure_truth_agreement. assumption.
  - exists logical_measure. split; [assumption |].
    rewrite natural_measure_truth_agreement. assumption.
Qed.

(** Unlike [identical_action_observation_bind_congruence], this composition
    theorem permits the two routes to have independently justified postludes.
    It is the common bridge needed when a representation invariant makes two
    syntactically different C tests observationally equivalent. *)
Theorem action_postlude_observation_bind_congruence :
  forall ActionObservation MacroObservation
    (fast_action generic_action : ActionObservation -> Prop)
    (fast_postlude generic_postlude :
      ActionObservation -> MacroObservation -> Prop),
    (forall action_observation,
      fast_action action_observation <-> generic_action action_observation) ->
    (forall action_observation observation,
      fast_postlude action_observation observation <->
      generic_postlude action_observation observation) ->
    forall observation,
      identical_action_observation_bind fast_action fast_postlude
        observation <->
      identical_action_observation_bind generic_action generic_postlude
        observation.
Proof.
  intros ActionObservation MacroObservation fast_action generic_action
    fast_postlude generic_postlude Haction Hpostlude observation.
  unfold identical_action_observation_bind.
  split; intros (action_observation & Hrun & Hobserve).
  - exists action_observation. split.
    + apply (proj1 (Haction action_observation)); assumption.
    + apply (proj1 (Hpostlude action_observation observation)); assumption.
  - exists action_observation. split.
    + apply (proj2 (Haction action_observation)); assumption.
    + apply (proj2 (Hpostlude action_observation observation)); assumption.
Qed.

(** Sequential composition used by generated opcode proofs whose cleanup is
    itself compiled from a guard-selected C route.  The cleanup relation is
    indexed by the exact action observation, so its initial memory can be the
    action's final memory.  This is stronger than merely comparing an
    abstract cleanup event beside the action result. *)
Definition action_postlude_cleanup_observation_bind
    {ActionObservation MacroObservation CleanupObservation : Type}
    (action : ActionObservation -> Prop)
    (postlude : ActionObservation -> MacroObservation -> Prop)
    (cleanup : ActionObservation -> CleanupObservation -> Prop)
    : (MacroObservation * CleanupObservation) -> Prop :=
  fun observation =>
    exists action_observation,
      action action_observation /\
      postlude action_observation (fst observation) /\
      cleanup action_observation (snd observation).

Theorem action_postlude_cleanup_observation_bind_congruence :
  forall ActionObservation MacroObservation CleanupObservation
    (fast_action generic_action : ActionObservation -> Prop)
    (fast_postlude generic_postlude :
      ActionObservation -> MacroObservation -> Prop)
    (fast_cleanup generic_cleanup :
      ActionObservation -> CleanupObservation -> Prop),
    (forall action_observation,
      fast_action action_observation <-> generic_action action_observation) ->
    (forall action_observation observation,
      fast_postlude action_observation observation <->
      generic_postlude action_observation observation) ->
    (forall action_observation observation,
      fast_cleanup action_observation observation <->
      generic_cleanup action_observation observation) ->
    forall observation,
      action_postlude_cleanup_observation_bind
        fast_action fast_postlude fast_cleanup observation <->
      action_postlude_cleanup_observation_bind
        generic_action generic_postlude generic_cleanup observation.
Proof.
  intros ActionObservation MacroObservation CleanupObservation
    fast_action generic_action fast_postlude generic_postlude
    fast_cleanup generic_cleanup Haction Hpostlude Hcleanup observation.
  unfold action_postlude_cleanup_observation_bind.
  split;
    intros (action_observation & Hrun & Hobserve & Hclean);
    exists action_observation; repeat split.
  - apply (proj1 (Haction action_observation)); assumption.
  - apply (proj1 (Hpostlude action_observation (fst observation)));
      assumption.
  - apply (proj1 (Hcleanup action_observation (snd observation)));
      assumption.
  - apply (proj2 (Haction action_observation)); assumption.
  - apply (proj2 (Hpostlude action_observation (fst observation)));
      assumption.
  - apply (proj2 (Hcleanup action_observation (snd observation)));
      assumption.
Qed.

(** Execution equivalence for source projections that differ only by a
    guard-selected statement.  These lemmas retain the two distinct Clight
    bodies; they do not rewrite both paths to one synthetic statement. *)
Definition statement_execution_agreement
    (left right : Clight.statement) : Prop :=
  forall function_entry ge environment initial_temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory left trace
      final_temporary_environment final_memory outcome <->
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory right trace
      final_temporary_environment final_memory outcome.

Lemma statement_execution_agreement_transitive :
  forall left middle right,
    statement_execution_agreement left middle ->
    statement_execution_agreement middle right ->
    statement_execution_agreement left right.
Proof.
  intros left middle right Hleft Hright function_entry ge environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  split; intro Hexec.
  - apply (proj1 (Hright function_entry ge environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome)).
    apply (proj1 (Hleft function_entry ge environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome)).
    exact Hexec.
  - apply (proj2 (Hleft function_entry ge environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome)).
    apply (proj2 (Hright function_entry ge environment
      initial_temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome)).
    exact Hexec.
Qed.

Lemma statement_sequence_right_execution_agreement :
  forall prefix left right,
    statement_execution_agreement left right ->
    statement_execution_agreement
      (Clight.Ssequence prefix left)
      (Clight.Ssequence prefix right).
Proof.
  intros prefix left right Hagree function_entry ge environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  split; intro Hexec; inversion Hexec; subst.
  - eapply ClightBigstep.exec_Sseq_1.
    + eassumption.
    + apply (proj1 (Hagree function_entry ge environment
        le1 m1 t2 final_temporary_environment final_memory outcome)).
      eassumption.
  - eapply ClightBigstep.exec_Sseq_2; eassumption.
  - eapply ClightBigstep.exec_Sseq_1.
    + eassumption.
    + apply (proj2 (Hagree function_entry ge environment
        le1 m1 t2 final_temporary_environment final_memory outcome)).
      eassumption.
  - eapply ClightBigstep.exec_Sseq_2; eassumption.
Qed.

Lemma statement_if_then_execution_agreement :
  forall condition left right otherwise,
    statement_execution_agreement left right ->
    statement_execution_agreement
      (Clight.Sifthenelse condition left otherwise)
      (Clight.Sifthenelse condition right otherwise).
Proof.
  intros condition left right otherwise Hagree function_entry ge environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  split; intro Hexec; inversion Hexec; subst.
  - eapply ClightBigstep.exec_Sifthenelse;
      [eassumption | eassumption |].
    destruct b.
    + apply (proj1 (Hagree function_entry ge environment
        initial_temporary_environment initial_memory trace
        final_temporary_environment final_memory outcome)).
      eassumption.
    + eassumption.
  - eapply ClightBigstep.exec_Sifthenelse;
      [eassumption | eassumption |].
    destruct b.
    + apply (proj2 (Hagree function_entry ge environment
        initial_temporary_environment initial_memory trace
        final_temporary_environment final_memory outcome)).
      eassumption.
    + eassumption.
Qed.

Lemma constant_true_branch_execution_agreement :
  forall selected unselected,
    statement_execution_agreement selected
      (Clight.Sifthenelse
        (Clight.Econst_int Integers.Int.one Ctypesdefs.tint)
        selected unselected).
Proof.
  intros selected unselected function_entry ge environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  split.
  - intro Hselected.
    eapply ClightBigstep.exec_Sifthenelse
      with (v1 := Values.Vint Integers.Int.one) (b := true).
    + constructor.
    + reflexivity.
    + exact Hselected.
  - intro Hguarded.
    inversion Hguarded; subst.
    inversion H5; subst; try solve [inversion H].
    simpl in H10.
    destruct b; try discriminate.
    exact H11.
Qed.

Lemma constant_false_branch_execution_agreement :
  forall selected unselected,
    statement_execution_agreement selected
      (Clight.Sifthenelse
        (Clight.Econst_int Integers.Int.zero Ctypesdefs.tint)
        unselected selected).
Proof.
  intros selected unselected function_entry ge environment
    initial_temporary_environment initial_memory trace
    final_temporary_environment final_memory outcome.
  split.
  - intro Hselected.
    eapply ClightBigstep.exec_Sifthenelse
      with (v1 := Values.Vint Integers.Int.zero) (b := false).
    + constructor.
    + reflexivity.
    + exact Hselected.
  - intro Hguarded.
    inversion Hguarded; subst.
    inversion H5; subst; try solve [inversion H].
    simpl in H10.
    destruct b; try discriminate.
    exact H11.
Qed.

(** CPython's synchronous generic generator path inserts a private
    [_PyEntryFrame] between the generator frame and the bytecode caller.  The
    inlined specialized path links the generator frame directly to that
    caller.  The private entry frame is administrative: generator resumption
    observes its caller by following through it, not by exposing the entry
    frame's address to Python code. *)
Inductive generator_previous_layout : Type :=
  | GeneratorDirectPrevious (caller : Values.val)
  | GeneratorEntryPrevious
      (private_entry_frame caller : Values.val).

Definition observe_generator_previous
    (layout : generator_previous_layout) : Values.val :=
  match layout with
  | GeneratorDirectPrevious caller => caller
  | GeneratorEntryPrevious _ caller => caller
  end.

Record generator_frame_entry_observation : Type := {
  observed_generator : Values.val;
  observed_logical_caller : Values.val;
  observed_pushed_value : Values.val;
  observed_previous_exception : Values.val;
  observed_current_exception : Values.val;
  observed_recursion_after_entry : Z;
  observed_yield_ip_delta : Z;
  observed_return_ip_delta : Z;
}.

Definition observe_generator_frame_entry
    (generator pushed_value previous_exception current_exception : Values.val)
    (recursion_after_entry yield_ip_delta return_ip_delta : Z)
    (layout : generator_previous_layout)
    : generator_frame_entry_observation :=
  {| observed_generator := generator;
     observed_logical_caller := observe_generator_previous layout;
     observed_pushed_value := pushed_value;
     observed_previous_exception := previous_exception;
     observed_current_exception := current_exception;
     observed_recursion_after_entry := recursion_after_entry;
     observed_yield_ip_delta := yield_ip_delta;
     observed_return_ip_delta := return_ip_delta |}.

Theorem generator_entry_frame_administration_quotient :
  forall generator caller private_entry_frame pushed_value
    previous_exception current_exception recursion_after_entry
    yield_ip_delta return_ip_delta,
    observe_generator_frame_entry generator pushed_value
      previous_exception current_exception recursion_after_entry
      yield_ip_delta return_ip_delta
      (GeneratorDirectPrevious caller) =
    observe_generator_frame_entry generator pushed_value
      previous_exception current_exception recursion_after_entry
      yield_ip_delta return_ip_delta
      (GeneratorEntryPrevious private_entry_frame caller).
Proof. reflexivity. Qed.

Inductive generator_continuation_observation : Type :=
  | GeneratorContinuationYield (value : Values.val)
  | GeneratorContinuationExhaust
  | GeneratorContinuationError.

(** The continuation itself remains arbitrary.  Thus this theorem does not
    assign a handwritten meaning to the interpreter or to a helper: it says
    that any one continuation selected from source has the same eventual
    Python-visible outcome when its normalized entry observation is equal. *)
Theorem generator_continuation_observation_agreement :
  forall (resume :
      generator_frame_entry_observation ->
      generator_continuation_observation)
    generator caller private_entry_frame pushed_value
    previous_exception current_exception recursion_after_entry
    yield_ip_delta return_ip_delta,
    resume
      (observe_generator_frame_entry generator pushed_value
        previous_exception current_exception recursion_after_entry
        yield_ip_delta return_ip_delta
        (GeneratorDirectPrevious caller)) =
    resume
      (observe_generator_frame_entry generator pushed_value
        previous_exception current_exception recursion_after_entry
        yield_ip_delta return_ip_delta
        (GeneratorEntryPrevious private_entry_frame caller)).
Proof.
  intros. f_equal.
Qed.

(** Source-derived normalization of [_Py_EnterRecursivePy].  Its C body uses
    the old value for [remaining-- <= 0] and invokes the slow checker only on
    that edge.  A specialized frame-transfer guard establishes [1 < r], so
    the generic entry decrements exactly once and never observes the slow
    checker.  The checker result remains arbitrary; no helper contract is
    assumed. *)
Record guarded_recursion_entry_observation : Type := {
  observed_recursion_remaining : Z;
  observed_recursion_too_deep : bool;
  observed_recursion_slow_check_called : bool;
}.

Definition direct_guarded_recursion_entry (remaining : Z)
    : guarded_recursion_entry_observation :=
  {| observed_recursion_remaining := remaining - 1;
     observed_recursion_too_deep := false;
     observed_recursion_slow_check_called := false |}.

Definition checked_guarded_recursion_entry
    (remaining : Z) (slow_check_result : bool)
    : guarded_recursion_entry_observation :=
  if Z.leb remaining 0 then
    {| observed_recursion_remaining := remaining - 1;
       observed_recursion_too_deep := slow_check_result;
       observed_recursion_slow_check_called := true |}
  else
    {| observed_recursion_remaining := remaining - 1;
       observed_recursion_too_deep := false;
       observed_recursion_slow_check_called := false |}.

Theorem guarded_recursion_entry_normalization :
  forall (remaining : Z) (slow_check_result : bool),
    (1 < remaining)%Z ->
    direct_guarded_recursion_entry remaining =
    checked_guarded_recursion_entry remaining slow_check_result.
Proof.
  intros remaining slow_check_result Hguard.
  unfold direct_guarded_recursion_entry,
    checked_guarded_recursion_entry.
  destruct (Z.leb remaining 0) eqn:Hle.
  - apply Z.leb_le in Hle. lia.
  - reflexivity.
Qed.

Theorem natural_measure_observation_bind_congruence :
  forall ActionObservation
    (fast_action generic_action : ActionObservation -> Prop)
    (measure_of : ActionObservation -> option Z),
    (forall action_observation,
      fast_action action_observation <-> generic_action action_observation) ->
    forall observation,
      identical_action_observation_bind fast_action
        (fast_natural_measure_postlude measure_of) observation <->
      identical_action_observation_bind generic_action
        (generic_natural_measure_postlude measure_of) observation.
Proof.
  intros ActionObservation fast_action generic_action measure_of
    Haction observation.
  apply action_postlude_observation_bind_congruence.
  - exact Haction.
  - apply natural_measure_postlude_agreement.
Qed.

(** A second representation capability covers source pairs in which the
    specialized path compares an object with a canonical singleton while the
    selected generic path reads a nonnegative measure.  A checked C observer
    packs three source predicates into one integer:

      bit 0 = the object is not the singleton (fast truth result),
      bit 1 = the measure is positive (generic truth result), and
      bit 2 = the measure is negative (generic error result).

    A valid singleton/measure representation therefore returns either [0]
    (the singleton with zero measure) or [3] (a non-singleton with positive
    measure).  This capability assigns no meaning to a CPython helper name;
    it only exposes the relation needed by the two observable postludes. *)
Definition singleton_measure_representation
    {ActionObservation : Type}
    (packed_code_of : ActionObservation -> option Z)
    (action_observation : ActionObservation) : Prop :=
  packed_code_of action_observation = Some 0%Z \/
  packed_code_of action_observation = Some 3%Z.

Definition fast_truth_of_singleton_measure_code
    (packed_code : Z) : bool :=
  Z.odd packed_code.

Definition generic_truth_of_singleton_measure_code
    (packed_code : Z) : bool :=
  Z.odd (Z.div packed_code 2).

Definition fast_singleton_measure_postlude
    {ActionObservation : Type}
    (packed_code_of : ActionObservation -> option Z)
    (action_observation : ActionObservation)
    (observation : unary_truth_macro_observation) : Prop :=
  exists packed_code,
    packed_code_of action_observation = Some packed_code /\
    (packed_code = 0%Z \/ packed_code = 3%Z) /\
    observation = unary_truth_observation_of_bool
      (fast_truth_of_singleton_measure_code packed_code).

Definition generic_singleton_measure_postlude
    {ActionObservation : Type}
    (packed_code_of : ActionObservation -> option Z)
    (action_observation : ActionObservation)
    (observation : unary_truth_macro_observation) : Prop :=
  exists packed_code,
    packed_code_of action_observation = Some packed_code /\
    (packed_code = 0%Z \/ packed_code = 3%Z) /\
    observation = unary_truth_observation_of_bool
      (generic_truth_of_singleton_measure_code packed_code).

Theorem singleton_measure_postlude_agreement :
  forall ActionObservation packed_code_of action_observation observation,
    @fast_singleton_measure_postlude ActionObservation packed_code_of
      action_observation observation <->
    @generic_singleton_measure_postlude ActionObservation packed_code_of
      action_observation observation.
Proof.
  intros ActionObservation packed_code_of action_observation observation.
  unfold fast_singleton_measure_postlude,
    generic_singleton_measure_postlude.
  split; intros (packed_code & Hcode & Hvalid & Hobservation).
  - exists packed_code. repeat split; try assumption.
    destruct Hvalid as [Hzero | Hthree].
    + subst packed_code. cbn in Hobservation |- *. exact Hobservation.
    + subst packed_code. cbn in Hobservation |- *. exact Hobservation.
  - exists packed_code. repeat split; try assumption.
    destruct Hvalid as [Hzero | Hthree].
    + subst packed_code. cbn in Hobservation |- *. exact Hobservation.
    + subst packed_code. cbn in Hobservation |- *. exact Hobservation.
Qed.

Theorem singleton_measure_observation_bind_congruence :
  forall ActionObservation
    (fast_action generic_action : ActionObservation -> Prop)
    (packed_code_of : ActionObservation -> option Z),
    (forall action_observation,
      fast_action action_observation <-> generic_action action_observation) ->
    forall observation,
      identical_action_observation_bind fast_action
        (fast_singleton_measure_postlude packed_code_of) observation <->
      identical_action_observation_bind generic_action
        (generic_singleton_measure_postlude packed_code_of) observation.
Proof.
  intros ActionObservation fast_action generic_action packed_code_of
    Haction observation.
  apply action_postlude_observation_bind_congruence.
  - exact Haction.
  - apply singleton_measure_postlude_agreement.
Qed.

(** A Python-level observation quotient for consuming exact-float actions.
    The preceding checked C action returns the computed IEEE-754 payload.
    Boxing may either expose that payload or raise the source-bound no-memory
    exception.  Allocation addresses, freelist state, refcount order, and the
    transient operand stack on the frame-unwinding error edge are erased. *)
Inductive resource_abstracted_float_binary_observation : Type :=
  | ResourceFloatBinarySuccess (payload : Values.val)
  | ResourceFloatBinaryMemoryError.

Inductive resource_abstracted_float_boxing_postlude
    {ActionObservation : Type}
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    : ActionObservation ->
      resource_abstracted_float_binary_observation -> Prop :=
  | resource_float_boxing_success :
      forall action_observation payload return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (payload, return_type)) ->
        resource_abstracted_float_boxing_postlude outcome_of
          action_observation (ResourceFloatBinarySuccess payload)
  | resource_float_boxing_memory_error :
      forall action_observation payload return_type,
        outcome_of action_observation =
          ClightBigstep.Out_return (Some (payload, return_type)) ->
        resource_abstracted_float_boxing_postlude outcome_of
          action_observation ResourceFloatBinaryMemoryError.

Definition resource_float_binary_success_input_consumption : nat := 2%nat.
Definition resource_float_binary_success_output_count : nat := 1%nat.

Theorem resource_abstracted_float_boxing_postlude_outcomes :
  forall ActionObservation outcome_of action_observation observation,
    @resource_abstracted_float_boxing_postlude ActionObservation outcome_of
      action_observation observation ->
    (exists payload,
      observation = ResourceFloatBinarySuccess payload) \/
    observation = ResourceFloatBinaryMemoryError.
Proof.
  intros ActionObservation outcome_of action_observation observation H.
  inversion H; subst; eauto.
Qed.

Definition generated_resource_abstracted_float_boxing_postlude
    {ActionObservation : Type}
    (receipt : generated_binary_postlude_receipt)
    (outcome_of : ActionObservation -> ClightBigstep.outcome)
    (action_observation : ActionObservation)
    (observation : resource_abstracted_float_binary_observation) : Prop :=
  generated_consuming_binary_postlude_valid receipt = true /\
  resource_abstracted_float_boxing_postlude outcome_of
    action_observation observation.

Theorem generated_resource_abstracted_float_boxing_postlude_outcomes :
  forall receipt ActionObservation outcome_of action_observation observation,
    @generated_resource_abstracted_float_boxing_postlude ActionObservation
      receipt outcome_of action_observation observation ->
    (exists payload,
      observation = ResourceFloatBinarySuccess payload) \/
    observation = ResourceFloatBinaryMemoryError.
Proof.
  intros receipt ActionObservation outcome_of action_observation observation
    (_ & Hpostlude).
  exact (resource_abstracted_float_boxing_postlude_outcomes
    ActionObservation outcome_of action_observation observation Hpostlude).
Qed.

(** A checked executable slice for the three result-placement forms emitted by
    generated Tier-1 unary targets.  The slice keeps the fast and generic C
    bodies distinct: an already canonical input can be preserved, a result can
    overwrite the current slot, or the stack can be popped and pushed.  The
    returned integer encodes exactly the observable pair [(top, depth)] as
    [top + 2 * depth], with Boolean [top]. *)
Inductive generated_unary_stack_commit_realization : Type :=
  | GeneratedPreserveInputSlot
  | GeneratedOverwriteCurrentSlot
  | GeneratedPopPushResult.

Definition generated_unary_stack_commit_return_expression
    (slot_identifier stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ebinop Cop.Oadd
    (Clight.Etempvar slot_identifier Ctypes.type_int32s)
    (Clight.Ebinop Cop.Omul
      (Clight.Econst_int (Integers.Int.repr 2) Ctypes.type_int32s)
      (Clight.Etempvar stack_pointer_identifier Ctypes.type_int32s)
      Ctypes.type_int32s)
    Ctypes.type_int32s.

Definition generated_unary_stack_commit_body
    (realization : generated_unary_stack_commit_realization)
    (input_identifier result_identifier slot_identifier
      stack_pointer_identifier : AST.ident) : Clight.statement :=
  let initialize_slot :=
    Clight.Sset slot_identifier
      (Clight.Etempvar input_identifier Ctypes.type_int32s) in
  let initialize_stack_pointer :=
    Clight.Sset stack_pointer_identifier
      (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s) in
  let return_observation :=
    Clight.Sreturn (Some
      (generated_unary_stack_commit_return_expression
        slot_identifier stack_pointer_identifier)) in
  let overwrite_slot :=
    Clight.Sset slot_identifier
      (Clight.Etempvar result_identifier Ctypes.type_int32s) in
  let pop_stack :=
    Clight.Sset stack_pointer_identifier
      (Clight.Ebinop Cop.Osub
        (Clight.Etempvar stack_pointer_identifier Ctypes.type_int32s)
        (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
        Ctypes.type_int32s) in
  let push_stack :=
    Clight.Sset stack_pointer_identifier
      (Clight.Ebinop Cop.Oadd
        (Clight.Etempvar stack_pointer_identifier Ctypes.type_int32s)
        (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
        Ctypes.type_int32s) in
  Clight.Ssequence initialize_slot
    (Clight.Ssequence initialize_stack_pointer
      match realization with
      | GeneratedPreserveInputSlot => return_observation
      | GeneratedOverwriteCurrentSlot =>
          Clight.Ssequence overwrite_slot return_observation
      | GeneratedPopPushResult =>
          Clight.Ssequence pop_stack
            (Clight.Ssequence overwrite_slot
              (Clight.Ssequence push_stack return_observation))
      end).

Definition generated_unary_stack_commit_top
    (realization : generated_unary_stack_commit_realization)
    (input result : Integers.Int.int) : Integers.Int.int :=
  match realization with
  | GeneratedPreserveInputSlot => input
  | GeneratedOverwriteCurrentSlot
  | GeneratedPopPushResult => result
  end.

Definition generated_unary_stack_commit_depth
    (_ : generated_unary_stack_commit_realization) : Integers.Int.int :=
  Integers.Int.repr 1.

Definition generated_unary_stack_commit_observation
    (realization : generated_unary_stack_commit_realization)
    (input result : Integers.Int.int) : Integers.Int.int :=
  Integers.Int.add
    (generated_unary_stack_commit_top realization input result)
    (Integers.Int.mul (Integers.Int.repr 2)
      (generated_unary_stack_commit_depth realization)).

Definition generated_unary_stack_commit_precondition
    (realization : generated_unary_stack_commit_realization)
    (input result : Integers.Int.int) : Prop :=
  match realization with
  | GeneratedPreserveInputSlot => input = result
  | GeneratedOverwriteCurrentSlot
  | GeneratedPopPushResult => True
  end.

Theorem generated_unary_stack_commit_normalization_agreement :
  forall fast_realization input result,
    generated_unary_stack_commit_precondition
      fast_realization input result ->
    generated_unary_stack_commit_observation
      fast_realization input result =
    generated_unary_stack_commit_observation
      GeneratedPopPushResult input result.
Proof.
  intros fast_realization input result Hprecondition.
  destruct fast_realization; cbn in Hprecondition |- *; try reflexivity.
  subst input. reflexivity.
Qed.

Theorem generated_unary_stack_commit_body_executes :
  forall function_entry ge environment temporary_environment memory
    realization input_identifier result_identifier slot_identifier
    stack_pointer_identifier input result,
    slot_identifier <> result_identifier ->
    stack_pointer_identifier <> result_identifier ->
    stack_pointer_identifier <> slot_identifier ->
    temporary_environment ! input_identifier =
      Some (Values.Vint input) ->
    temporary_environment ! result_identifier =
      Some (Values.Vint result) ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory
        (generated_unary_stack_commit_body realization input_identifier
          result_identifier slot_identifier stack_pointer_identifier)
        Events.E0 final_temporary_environment memory
        (ClightBigstep.Out_return
          (Some (Values.Vint
            (generated_unary_stack_commit_observation
              realization input result), Ctypes.type_int32s))).
Proof.
  intros function_entry ge environment temporary_environment memory
    realization input_identifier result_identifier slot_identifier
    stack_pointer_identifier input result Hslot_result Hsp_result
    Hsp_slot Hinput Hresult.
  destruct realization.
  - exists (PTree.set stack_pointer_identifier
      (Values.Vint (Integers.Int.repr 1))
      (PTree.set slot_identifier (Values.Vint input)
        temporary_environment)).
    unfold generated_unary_stack_commit_body.
    cbn.
    unfold generated_unary_stack_commit_observation,
      generated_unary_stack_commit_top,
      generated_unary_stack_commit_depth,
      generated_unary_stack_commit_return_expression.
    eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Etempvar. exact Hinput.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply Clight.eval_Econst_int.
      * apply ClightBigstep.exec_Sreturn_some.
        eapply Clight.eval_Ebinop.
        -- apply Clight.eval_Etempvar.
           rewrite PTree.gso by congruence. apply PTree.gss.
        -- eapply Clight.eval_Ebinop.
           ++ apply Clight.eval_Econst_int.
           ++ apply Clight.eval_Etempvar. apply PTree.gss.
           ++ reflexivity.
        -- reflexivity.
  - exists (PTree.set slot_identifier (Values.Vint result)
      (PTree.set stack_pointer_identifier
        (Values.Vint (Integers.Int.repr 1))
        (PTree.set slot_identifier (Values.Vint input)
          temporary_environment))).
    unfold generated_unary_stack_commit_body.
    cbn.
    unfold generated_unary_stack_commit_observation,
      generated_unary_stack_commit_top,
      generated_unary_stack_commit_depth,
      generated_unary_stack_commit_return_expression.
    eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Etempvar. exact Hinput.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply Clight.eval_Econst_int.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- apply ClightBigstep.exec_Sset.
           apply Clight.eval_Etempvar.
           rewrite PTree.gso by congruence.
           rewrite PTree.gso by congruence. exact Hresult.
        -- apply ClightBigstep.exec_Sreturn_some.
           eapply Clight.eval_Ebinop.
           ++ apply Clight.eval_Etempvar. apply PTree.gss.
           ++ eapply Clight.eval_Ebinop.
              ** apply Clight.eval_Econst_int.
              ** apply Clight.eval_Etempvar.
                 rewrite PTree.gso by congruence. apply PTree.gss.
              ** reflexivity.
           ++ reflexivity.
  - exists (PTree.set stack_pointer_identifier
      (Values.Vint (Integers.Int.add
        (Integers.Int.sub (Integers.Int.repr 1) (Integers.Int.repr 1))
        (Integers.Int.repr 1)))
      (PTree.set slot_identifier (Values.Vint result)
        (PTree.set stack_pointer_identifier
          (Values.Vint (Integers.Int.sub
            (Integers.Int.repr 1) (Integers.Int.repr 1)))
          (PTree.set stack_pointer_identifier
            (Values.Vint (Integers.Int.repr 1))
            (PTree.set slot_identifier (Values.Vint input)
              temporary_environment))))).
    unfold generated_unary_stack_commit_body.
    cbn.
    unfold generated_unary_stack_commit_observation,
      generated_unary_stack_commit_top,
      generated_unary_stack_commit_depth,
      generated_unary_stack_commit_return_expression.
    eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Etempvar. exact Hinput.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply Clight.eval_Econst_int.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- apply ClightBigstep.exec_Sset.
           eapply Clight.eval_Ebinop.
           ++ apply Clight.eval_Etempvar. apply PTree.gss.
           ++ apply Clight.eval_Econst_int.
           ++ reflexivity.
        -- eapply ClightBigstep.exec_Sseq_1 with
             (t1 := Events.E0) (t2 := Events.E0).
           ++ apply ClightBigstep.exec_Sset.
              apply Clight.eval_Etempvar.
              rewrite PTree.gso by congruence.
              rewrite PTree.gso by congruence.
              rewrite PTree.gso by congruence. exact Hresult.
           ++ eapply ClightBigstep.exec_Sseq_1 with
                (t1 := Events.E0) (t2 := Events.E0).
              ** apply ClightBigstep.exec_Sset.
                 eapply Clight.eval_Ebinop.
                 --- apply Clight.eval_Etempvar.
                     rewrite PTree.gso by congruence. apply PTree.gss.
                 --- apply Clight.eval_Econst_int.
                 --- reflexivity.
              ** apply ClightBigstep.exec_Sreturn_some.
                 eapply Clight.eval_Ebinop.
                 --- apply Clight.eval_Etempvar.
                     rewrite PTree.gso by congruence. apply PTree.gss.
                 --- eapply Clight.eval_Ebinop.
                     +++ apply Clight.eval_Econst_int.
                     +++ apply Clight.eval_Etempvar. apply PTree.gss.
                     +++ reflexivity.
                 --- reflexivity.
Qed.

(** A lower stack-memory slice.  Unlike the preceding integer encoding, this
    grammar keeps the generated C pointer arithmetic and the write to the
    actual top stack cell.  Final memories are observed only through the
    returned top value and the restored stack-pointer temporary. *)
Inductive generated_unary_stack_memory_realization : Type :=
  | GeneratedMemoryPreserveInput
  | GeneratedMemoryOverwriteCurrent
  | GeneratedMemoryConditionalBalancedOverwrite
  | GeneratedMemoryPopPush.

Definition generated_unary_stack_memory_observed_value_type : Ctypes.type :=
  Ctypes.Tpointer Ctypes.Tvoid Ctypes.noattr.

Definition generated_unary_stack_memory_pointer_type : Ctypes.type :=
  Ctypes.Tpointer generated_unary_stack_memory_observed_value_type
    Ctypes.noattr.

Definition generated_unary_stack_memory_stride : Integers.ptrofs :=
  Integers.Ptrofs.repr 8.

Definition generated_unary_stack_memory_top_offset
    (stack_pointer_offset : Integers.ptrofs) : Integers.ptrofs :=
  Integers.Ptrofs.sub stack_pointer_offset
    generated_unary_stack_memory_stride.

Theorem generated_unary_stack_memory_pointer_round_trip :
  forall stack_pointer_offset,
    Integers.Ptrofs.add
      (generated_unary_stack_memory_top_offset stack_pointer_offset)
      generated_unary_stack_memory_stride = stack_pointer_offset.
Proof.
  intros stack_pointer_offset.
  unfold generated_unary_stack_memory_top_offset.
  rewrite Integers.Ptrofs.sub_add_opp.
  rewrite Integers.Ptrofs.add_assoc.
  rewrite (Integers.Ptrofs.add_commut
    (Integers.Ptrofs.neg generated_unary_stack_memory_stride)
    generated_unary_stack_memory_stride).
  rewrite Integers.Ptrofs.add_neg_zero.
  apply Integers.Ptrofs.add_zero.
Qed.

Definition generated_unary_stack_memory_top_expression
    (stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ederef
    (Clight.Ebinop Cop.Oadd
      (Clight.Etempvar stack_pointer_identifier
        generated_unary_stack_memory_pointer_type)
    (Clight.Eunop Cop.Oneg
        (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
        Ctypes.type_int32s)
      generated_unary_stack_memory_pointer_type)
    generated_unary_stack_memory_observed_value_type.

Definition generated_unary_stack_memory_pop_expression
    (stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ebinop Cop.Osub
    (Clight.Etempvar stack_pointer_identifier
      generated_unary_stack_memory_pointer_type)
    (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
    generated_unary_stack_memory_pointer_type.

Definition generated_unary_stack_memory_push_expression
    (stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ebinop Cop.Oadd
    (Clight.Etempvar stack_pointer_identifier
      generated_unary_stack_memory_pointer_type)
    (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
    generated_unary_stack_memory_pointer_type.

Definition generated_unary_stack_memory_zero_index_expression
    (stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ederef
    (Clight.Ebinop Cop.Oadd
      (Clight.Etempvar stack_pointer_identifier
        generated_unary_stack_memory_pointer_type)
      (Clight.Econst_int (Integers.Int.repr 0) Ctypes.type_int32s)
      generated_unary_stack_memory_pointer_type)
    generated_unary_stack_memory_observed_value_type.

Definition generated_unary_stack_memory_return_suffix
    (stack_pointer_identifier result_temporary_identifier : AST.ident) :
    Clight.statement :=
  Clight.Ssequence
    (Clight.Sset result_temporary_identifier
      (generated_unary_stack_memory_top_expression
        stack_pointer_identifier))
    (Clight.Sreturn (Some
      (Clight.Etempvar result_temporary_identifier
        generated_unary_stack_memory_observed_value_type))).

Definition generated_unary_stack_memory_conditional_balance
    (stack_pointer_identifier selected_true_identifier : AST.ident) :
    Clight.statement :=
  Clight.Sifthenelse
    (Clight.Etempvar selected_true_identifier Ctypes.type_int32s)
    (Clight.Ssequence
      (Clight.Sset stack_pointer_identifier
        (generated_unary_stack_memory_pop_expression
          stack_pointer_identifier))
      (Clight.Sset stack_pointer_identifier
        (generated_unary_stack_memory_push_expression
          stack_pointer_identifier)))
    Clight.Sskip.

Definition generated_unary_stack_memory_body
    (realization : generated_unary_stack_memory_realization)
    (stack_pointer_identifier result_identifier selected_true_identifier
      result_temporary_identifier : AST.ident) : Clight.statement :=
  let pop := Clight.Sset stack_pointer_identifier
    (generated_unary_stack_memory_pop_expression
      stack_pointer_identifier) in
  let push := Clight.Sset stack_pointer_identifier
    (generated_unary_stack_memory_push_expression
      stack_pointer_identifier) in
  let overwrite_current := Clight.Sassign
    (generated_unary_stack_memory_top_expression
      stack_pointer_identifier)
    (Clight.Etempvar result_identifier
      generated_unary_stack_memory_observed_value_type) in
  let overwrite_zero := Clight.Sassign
    (generated_unary_stack_memory_zero_index_expression
      stack_pointer_identifier)
    (Clight.Etempvar result_identifier
      generated_unary_stack_memory_observed_value_type) in
  let return_suffix := generated_unary_stack_memory_return_suffix
    stack_pointer_identifier result_temporary_identifier in
  match realization with
  | GeneratedMemoryPreserveInput => return_suffix
  | GeneratedMemoryOverwriteCurrent =>
      Clight.Ssequence overwrite_current return_suffix
  | GeneratedMemoryConditionalBalancedOverwrite =>
      Clight.Ssequence
        (generated_unary_stack_memory_conditional_balance
          stack_pointer_identifier selected_true_identifier)
        (Clight.Ssequence overwrite_current return_suffix)
  | GeneratedMemoryPopPush =>
      Clight.Ssequence pop
        (Clight.Ssequence overwrite_zero
          (Clight.Ssequence push return_suffix))
  end.

Theorem generated_unary_stack_memory_top_lvalue :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Clight.eval_lvalue ge environment temporary_environment memory
      (generated_unary_stack_memory_top_expression
        stack_pointer_identifier)
      block
      (generated_unary_stack_memory_top_offset stack_pointer_offset)
      Ctypes.Full.
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset Hstack_pointer.
  unfold generated_unary_stack_memory_top_expression.
  apply Clight.eval_Ederef.
  eapply Clight.eval_Ebinop.
  - apply Clight.eval_Etempvar. exact Hstack_pointer.
  - eapply Clight.eval_Eunop.
    + apply Clight.eval_Econst_int.
    + reflexivity.
  - unfold generated_unary_stack_memory_top_offset,
      generated_unary_stack_memory_stride,
      generated_unary_stack_memory_pointer_type.
    cbn.
    rewrite Integers.Ptrofs.sub_add_opp.
    f_equal.
Qed.

Theorem generated_unary_stack_memory_top_expression_value :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset value,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Memory.Mem.loadv AST.Mptr memory
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset)) =
      Some value ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_unary_stack_memory_top_expression
        stack_pointer_identifier) value.
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset value
    Hstack_pointer Hload.
  eapply Clight.eval_Elvalue.
  - apply generated_unary_stack_memory_top_lvalue.
    exact Hstack_pointer.
  - eapply Clight.deref_loc_value with (chunk := AST.Mptr).
    + unfold generated_unary_stack_memory_top_expression,
        generated_unary_stack_memory_observed_value_type.
      cbn. reflexivity.
    + exact Hload.
Qed.

Theorem generated_unary_stack_memory_pop_expression_value :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_unary_stack_memory_pop_expression
        stack_pointer_identifier)
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset)).
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset Hstack_pointer.
  unfold generated_unary_stack_memory_pop_expression.
  eapply Clight.eval_Ebinop.
  - apply Clight.eval_Etempvar. exact Hstack_pointer.
  - apply Clight.eval_Econst_int.
  - unfold generated_unary_stack_memory_top_offset,
      generated_unary_stack_memory_stride,
      generated_unary_stack_memory_pointer_type.
    cbn. f_equal.
Qed.

Theorem generated_unary_stack_memory_push_expression_value :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset)) ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_unary_stack_memory_push_expression
        stack_pointer_identifier)
      (Values.Vptr block stack_pointer_offset).
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset Hstack_pointer.
  unfold generated_unary_stack_memory_push_expression.
  eapply Clight.eval_Ebinop.
  - apply Clight.eval_Etempvar. exact Hstack_pointer.
  - apply Clight.eval_Econst_int.
  - unfold generated_unary_stack_memory_pointer_type.
    cbn.
    rewrite generated_unary_stack_memory_pointer_round_trip.
    reflexivity.
Qed.

Theorem generated_unary_stack_memory_zero_index_lvalue :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Clight.eval_lvalue ge environment temporary_environment memory
      (generated_unary_stack_memory_zero_index_expression
        stack_pointer_identifier)
      block stack_pointer_offset Ctypes.Full.
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset Hstack_pointer.
  unfold generated_unary_stack_memory_zero_index_expression.
  apply Clight.eval_Ederef.
  eapply Clight.eval_Ebinop.
  - apply Clight.eval_Etempvar. exact Hstack_pointer.
  - apply Clight.eval_Econst_int.
  - unfold generated_unary_stack_memory_pointer_type.
    cbn. rewrite Integers.Ptrofs.add_zero. reflexivity.
Qed.

Theorem generated_unary_stack_memory_load_after_store :
  forall initial_memory final_memory block offset
    result_block result_offset,
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr block offset)
      (Values.Vptr result_block result_offset) =
      Some final_memory ->
    Memory.Mem.loadv AST.Mptr final_memory
      (Values.Vptr block offset) =
      Some (Values.Vptr result_block result_offset).
Proof.
  intros initial_memory final_memory block offset
    result_block result_offset Hstore.
  unfold Memory.Mem.storev in Hstore.
  unfold Memory.Mem.loadv.
  eapply Memory.Mem.load_store_same in Hstore.
  exact Hstore.
Qed.

Theorem generated_unary_stack_memory_return_suffix_executes :
  forall function_entry ge environment temporary_environment memory
    stack_pointer_identifier result_temporary_identifier block
    stack_pointer_offset result_block result_offset,
    result_temporary_identifier <> stack_pointer_identifier ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Memory.Mem.loadv AST.Mptr memory
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset)) =
      Some (Values.Vptr result_block result_offset) ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (generated_unary_stack_memory_return_suffix
        stack_pointer_identifier result_temporary_identifier)
      Events.E0
      (PTree.set result_temporary_identifier
        (Values.Vptr result_block result_offset)
        temporary_environment)
      memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr result_block result_offset,
          generated_unary_stack_memory_observed_value_type))) /\
    (PTree.set result_temporary_identifier
      (Values.Vptr result_block result_offset)
      temporary_environment) ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset).
Proof.
  intros function_entry ge environment temporary_environment memory
    stack_pointer_identifier result_temporary_identifier block
    stack_pointer_offset result_block result_offset Htemporary_stack
    Hstack_pointer Hload.
  split.
  - unfold generated_unary_stack_memory_return_suffix.
    eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset.
      eapply generated_unary_stack_memory_top_expression_value;
        eassumption.
    + apply ClightBigstep.exec_Sreturn_some.
      apply Clight.eval_Etempvar. apply PTree.gss.
  - rewrite PTree.gso by congruence. exact Hstack_pointer.
Qed.

Theorem generated_unary_stack_memory_overwrite_current_executes :
  forall function_entry ge environment temporary_environment initial_memory
    final_memory stack_pointer_identifier result_identifier block
    stack_pointer_offset result_block result_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    temporary_environment ! result_identifier =
      Some (Values.Vptr result_block result_offset) ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset))
      (Values.Vptr result_block result_offset) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.Sassign
        (generated_unary_stack_memory_top_expression
          stack_pointer_identifier)
        (Clight.Etempvar result_identifier
          generated_unary_stack_memory_observed_value_type))
      Events.E0 temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    final_memory stack_pointer_identifier result_identifier block
    stack_pointer_offset result_block result_offset Hstack_pointer
    Hresult Hstore.
  eapply ClightBigstep.exec_Sassign.
  - apply generated_unary_stack_memory_top_lvalue.
    exact Hstack_pointer.
  - apply Clight.eval_Etempvar. exact Hresult.
  - reflexivity.
  - eapply Clight.assign_loc_value with (chunk := AST.Mptr).
    + reflexivity.
    + exact Hstore.
Qed.

Theorem generated_unary_stack_memory_overwrite_zero_executes :
  forall function_entry ge environment temporary_environment initial_memory
    final_memory stack_pointer_identifier result_identifier block
    stack_pointer_offset result_block result_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    temporary_environment ! result_identifier =
      Some (Values.Vptr result_block result_offset) ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr block stack_pointer_offset)
      (Values.Vptr result_block result_offset) =
      Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.Sassign
        (generated_unary_stack_memory_zero_index_expression
          stack_pointer_identifier)
        (Clight.Etempvar result_identifier
          generated_unary_stack_memory_observed_value_type))
      Events.E0 temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    final_memory stack_pointer_identifier result_identifier block
    stack_pointer_offset result_block result_offset Hstack_pointer
    Hresult Hstore.
  eapply ClightBigstep.exec_Sassign.
  - apply generated_unary_stack_memory_zero_index_lvalue.
    exact Hstack_pointer.
  - apply Clight.eval_Etempvar. exact Hresult.
  - reflexivity.
  - eapply Clight.assign_loc_value with (chunk := AST.Mptr).
    + reflexivity.
    + exact Hstore.
Qed.

Definition generated_unary_stack_memory_access_condition
    (realization : generated_unary_stack_memory_realization)
    (initial_memory final_memory : Memory.Mem.mem)
    (block : Values.block) (stack_pointer_offset : Integers.ptrofs)
    (result_block : Values.block) (result_offset : Integers.ptrofs) : Prop :=
  match realization with
  | GeneratedMemoryPreserveInput =>
      final_memory = initial_memory /\
      Memory.Mem.loadv AST.Mptr initial_memory
        (Values.Vptr block
          (generated_unary_stack_memory_top_offset
            stack_pointer_offset)) =
        Some (Values.Vptr result_block result_offset)
  | GeneratedMemoryOverwriteCurrent
  | GeneratedMemoryConditionalBalancedOverwrite
  | GeneratedMemoryPopPush =>
      Memory.Mem.storev AST.Mptr initial_memory
        (Values.Vptr block
          (generated_unary_stack_memory_top_offset
            stack_pointer_offset))
        (Values.Vptr result_block result_offset) = Some final_memory
  end.

Definition generated_unary_stack_memory_boolean_result
    (result : Integers.Int.int) : Prop :=
  result = Integers.Int.zero \/ result = Integers.Int.one.

Theorem generated_unary_stack_memory_conditional_balance_executes :
  forall function_entry ge environment temporary_environment memory
    stack_pointer_identifier selected_true_identifier result_identifier
    block stack_pointer_offset result_block result_offset truth,
    stack_pointer_identifier <> selected_true_identifier ->
    stack_pointer_identifier <> result_identifier ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    temporary_environment ! selected_true_identifier =
      Some (Values.Vint truth) ->
    temporary_environment ! result_identifier =
      Some (Values.Vptr result_block result_offset) ->
    generated_unary_stack_memory_boolean_result truth ->
    exists balanced_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment memory
        (generated_unary_stack_memory_conditional_balance
          stack_pointer_identifier selected_true_identifier)
        Events.E0 balanced_environment memory ClightBigstep.Out_normal /\
      balanced_environment ! stack_pointer_identifier =
        Some (Values.Vptr block stack_pointer_offset) /\
      balanced_environment ! selected_true_identifier =
        Some (Values.Vint truth) /\
      balanced_environment ! result_identifier =
        Some (Values.Vptr result_block result_offset).
Proof.
  intros function_entry ge environment temporary_environment memory
    stack_pointer_identifier selected_true_identifier result_identifier
    block stack_pointer_offset result_block result_offset truth
    Hstack_selected Hstack_result Hstack_pointer Hselected Hresult Hboolean.
  destruct Hboolean as [Hzero | Hone].
  - subst truth. exists temporary_environment.
    repeat split; try assumption.
    unfold generated_unary_stack_memory_conditional_balance.
    eapply ClightBigstep.exec_Sifthenelse with (b := false).
    + apply Clight.eval_Etempvar. exact Hselected.
    + reflexivity.
    + apply ClightBigstep.exec_Sskip.
  - subst truth.
    set (popped_environment := PTree.set stack_pointer_identifier
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset))
      temporary_environment).
    set (balanced_environment := PTree.set stack_pointer_identifier
      (Values.Vptr block stack_pointer_offset) popped_environment).
    exists balanced_environment.
    split.
    + unfold generated_unary_stack_memory_conditional_balance.
      eapply ClightBigstep.exec_Sifthenelse with (b := true).
      * apply Clight.eval_Etempvar. exact Hselected.
      * reflexivity.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- apply ClightBigstep.exec_Sset.
           apply generated_unary_stack_memory_pop_expression_value.
           exact Hstack_pointer.
        -- apply ClightBigstep.exec_Sset.
           apply generated_unary_stack_memory_push_expression_value.
           apply PTree.gss.
    + repeat split.
      * apply PTree.gss.
      * unfold balanced_environment, popped_environment.
        rewrite PTree.gso by congruence.
        rewrite PTree.gso by congruence. exact Hselected.
      * unfold balanced_environment, popped_environment.
        rewrite PTree.gso by congruence.
        rewrite PTree.gso by congruence. exact Hresult.
Qed.

Theorem generated_unary_stack_memory_body_executes :
  forall function_entry ge environment temporary_environment initial_memory
    final_memory realization stack_pointer_identifier result_identifier
    selected_true_identifier result_temporary_identifier block
    stack_pointer_offset result_block result_offset truth,
    stack_pointer_identifier <> result_identifier ->
    stack_pointer_identifier <> selected_true_identifier ->
    result_temporary_identifier <> stack_pointer_identifier ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    temporary_environment ! result_identifier =
      Some (Values.Vptr result_block result_offset) ->
    temporary_environment ! selected_true_identifier =
      Some (Values.Vint truth) ->
    generated_unary_stack_memory_boolean_result truth ->
    generated_unary_stack_memory_access_condition realization
      initial_memory final_memory block stack_pointer_offset
      result_block result_offset ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (generated_unary_stack_memory_body realization
          stack_pointer_identifier result_identifier
          selected_true_identifier
          result_temporary_identifier)
        Events.E0 final_temporary_environment final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr result_block result_offset,
            generated_unary_stack_memory_observed_value_type))) /\
      final_temporary_environment ! stack_pointer_identifier =
        Some (Values.Vptr block stack_pointer_offset).
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    final_memory realization stack_pointer_identifier result_identifier
    selected_true_identifier result_temporary_identifier block
    stack_pointer_offset result_block result_offset truth
    Hstack_result Hstack_selected Htemporary_stack Hstack_pointer Hresult
    Hselected Hboolean Haccess.
  destruct realization.
  - cbn in Haccess. destruct Haccess as [-> Hload].
    exists (PTree.set result_temporary_identifier
      (Values.Vptr result_block result_offset) temporary_environment).
    unfold generated_unary_stack_memory_body. cbn.
    apply generated_unary_stack_memory_return_suffix_executes;
      assumption.
  - cbn in Haccess.
    exists (PTree.set result_temporary_identifier
      (Values.Vptr result_block result_offset) temporary_environment).
    unfold generated_unary_stack_memory_body. cbn.
    split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * eapply generated_unary_stack_memory_overwrite_current_executes;
          eassumption.
      * assert (Hload :=
          generated_unary_stack_memory_load_after_store
            initial_memory final_memory block
            (generated_unary_stack_memory_top_offset stack_pointer_offset)
            result_block result_offset Haccess).
        destruct (generated_unary_stack_memory_return_suffix_executes
          function_entry ge environment temporary_environment final_memory
          stack_pointer_identifier result_temporary_identifier block
          stack_pointer_offset result_block result_offset Htemporary_stack
          Hstack_pointer Hload)
          as [Hsuffix _].
        exact Hsuffix.
    + rewrite PTree.gso by congruence. exact Hstack_pointer.
  - cbn in Haccess.
    destruct
      (generated_unary_stack_memory_conditional_balance_executes
        function_entry ge environment temporary_environment initial_memory
        stack_pointer_identifier selected_true_identifier result_identifier
        block stack_pointer_offset result_block result_offset truth
        Hstack_selected Hstack_result Hstack_pointer Hselected Hresult
        Hboolean)
      as (balanced_environment & Hbalance & Hbalanced_stack &
        Hbalanced_selected & Hbalanced_result).
    exists (PTree.set result_temporary_identifier
      (Values.Vptr result_block result_offset) balanced_environment).
    unfold generated_unary_stack_memory_body. cbn.
    split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * exact Hbalance.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- eapply generated_unary_stack_memory_overwrite_current_executes;
             eassumption.
        -- assert (Hload :=
             generated_unary_stack_memory_load_after_store
               initial_memory final_memory block
               (generated_unary_stack_memory_top_offset
                 stack_pointer_offset)
               result_block result_offset Haccess).
           destruct (generated_unary_stack_memory_return_suffix_executes
             function_entry ge environment balanced_environment final_memory
             stack_pointer_identifier result_temporary_identifier block
             stack_pointer_offset result_block result_offset
             Htemporary_stack Hbalanced_stack Hload) as [Hsuffix _].
           exact Hsuffix.
    + rewrite PTree.gso by congruence. exact Hbalanced_stack.
  - cbn in Haccess.
    set (popped_environment := PTree.set stack_pointer_identifier
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset))
      temporary_environment).
    set (restored_environment := PTree.set stack_pointer_identifier
      (Values.Vptr block stack_pointer_offset) popped_environment).
    exists (PTree.set result_temporary_identifier
      (Values.Vptr result_block result_offset) restored_environment).
    unfold generated_unary_stack_memory_body. cbn.
    split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply generated_unary_stack_memory_pop_expression_value.
        exact Hstack_pointer.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- eapply generated_unary_stack_memory_overwrite_zero_executes.
           ++ apply PTree.gss.
           ++ rewrite PTree.gso by congruence. exact Hresult.
           ++ exact Haccess.
        -- eapply ClightBigstep.exec_Sseq_1 with
             (t1 := Events.E0) (t2 := Events.E0).
           ++ apply ClightBigstep.exec_Sset.
              apply generated_unary_stack_memory_push_expression_value.
              apply PTree.gss.
           ++ assert (Hload :=
                generated_unary_stack_memory_load_after_store
                  initial_memory final_memory block
                  (generated_unary_stack_memory_top_offset
                    stack_pointer_offset)
                  result_block result_offset Haccess).
              destruct
                (generated_unary_stack_memory_return_suffix_executes
                  function_entry ge environment restored_environment
                  final_memory stack_pointer_identifier
                  result_temporary_identifier block stack_pointer_offset
                  result_block result_offset Htemporary_stack
                  (PTree.gss _ _ _) Hload)
                as [Hsuffix _].
              exact Hsuffix.
    + rewrite PTree.gso by congruence. apply PTree.gss.
Qed.

(** The frame publication helper remains real C rather than a handwritten
    semantic atom.  [clightgen] binds its selected body to this structural
    field-store schema; this lemma turns that syntax into the small contract
    needed by the cleanup observation proof.  The lvalue premise deliberately
    leaves the concrete interpreter-frame layout to the compiled module. *)
Definition generated_frame_stackpointer_pointer_type : Ctypes.type :=
  generated_unary_stack_memory_pointer_type.

Definition generated_frame_stackpointer_frame_pointer_type
    (frame_struct : AST.ident) : Ctypes.type :=
  Ctypes.Tpointer (Ctypes.Tstruct frame_struct Ctypes.noattr)
    Ctypes.noattr.

Definition generated_frame_stackpointer_lvalue
    (frame_identifier frame_struct stackpointer_field : AST.ident) :
    Clight.expr :=
  Clight.Efield
    (Clight.Ederef
      (Clight.Etempvar frame_identifier
        (generated_frame_stackpointer_frame_pointer_type frame_struct))
      (Ctypes.Tstruct frame_struct Ctypes.noattr))
    stackpointer_field
    generated_frame_stackpointer_pointer_type.

Definition generated_frame_set_stackpointer_helper_body
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident) : Clight.statement :=
  Clight.Sassign
    (generated_frame_stackpointer_lvalue frame_identifier frame_struct
      stackpointer_field)
    (Clight.Etempvar stack_pointer_identifier
      generated_frame_stackpointer_pointer_type).

Theorem generated_frame_set_stackpointer_helper_body_executes :
  forall function_entry ge environment temporary_environment
    initial_memory final_memory frame_identifier stack_pointer_identifier
    frame_struct stackpointer_field frame_block frame_offset
    field_block field_offset stack_block stack_offset,
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr stack_block stack_offset) ->
    Clight.eval_lvalue ge environment temporary_environment initial_memory
      (generated_frame_stackpointer_lvalue frame_identifier frame_struct
        stackpointer_field)
      field_block field_offset Ctypes.Full ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr field_block field_offset)
      (Values.Vptr stack_block stack_offset) = Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (generated_frame_set_stackpointer_helper_body frame_identifier
        stack_pointer_identifier frame_struct stackpointer_field)
      Events.E0 temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment
    initial_memory final_memory frame_identifier stack_pointer_identifier
    frame_struct stackpointer_field frame_block frame_offset
    field_block field_offset stack_block stack_offset
    Hframe Hstack Hfield Hstore.
  unfold generated_frame_set_stackpointer_helper_body.
  eapply ClightBigstep.exec_Sassign with
      (v2 := Values.Vptr stack_block stack_offset)
      (v := Values.Vptr stack_block stack_offset).
  - exact Hfield.
  - apply Clight.eval_Etempvar. exact Hstack.
  - reflexivity.
  - eapply Clight.assign_loc_value with (chunk := AST.Mptr).
    + reflexivity.
    + exact Hstore.
Qed.

Theorem generated_empty_frame_validity_helper_body_executes :
  forall function_entry ge environment temporary_environment memory,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory Clight.Sskip Events.E0
      temporary_environment memory ClightBigstep.Out_normal.
Proof. intros. apply ClightBigstep.exec_Sskip. Qed.

(** Canonical complete helper functions and their source-level call sites.
    These definitions let a generated certificate prove that replacing a
    static-inline call by its body is a semantic inlining, not merely a body
    shape comparison. *)
Definition generated_frame_set_stackpointer_helper_function
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident) : Clight.function :=
  {| Clight.fn_return := Ctypes.Tvoid;
     Clight.fn_callconv := AST.cc_default;
     Clight.fn_params :=
       ((frame_identifier, generated_frame_stackpointer_frame_pointer_type
          frame_struct) ::
        (stack_pointer_identifier,
          generated_frame_stackpointer_pointer_type) :: nil);
     Clight.fn_vars := nil;
     Clight.fn_temps := nil;
     Clight.fn_body :=
       generated_frame_set_stackpointer_helper_body frame_identifier
         stack_pointer_identifier frame_struct stackpointer_field |}.

Definition generated_empty_frame_validity_helper_function
    (frame_identifier frame_struct : AST.ident) : Clight.function :=
  {| Clight.fn_return := Ctypes.Tvoid;
     Clight.fn_callconv := AST.cc_default;
     Clight.fn_params :=
       ((frame_identifier, generated_frame_stackpointer_frame_pointer_type
          frame_struct) :: nil);
     Clight.fn_vars := nil;
     Clight.fn_temps := nil;
     Clight.fn_body := Clight.Sskip |}.

Definition generated_frame_set_stackpointer_call
    (function_identifier frame_identifier stack_pointer_identifier
      frame_struct : AST.ident) : Clight.statement :=
  Clight.Scall None
    (Clight.Evar function_identifier
      (Ctypes.Tfunction
        ((generated_frame_stackpointer_frame_pointer_type frame_struct) ::
         generated_frame_stackpointer_pointer_type :: nil)
        Ctypes.Tvoid AST.cc_default))
    ((Clight.Etempvar frame_identifier
        (generated_frame_stackpointer_frame_pointer_type frame_struct)) ::
     (Clight.Etempvar stack_pointer_identifier
        generated_frame_stackpointer_pointer_type) :: nil).

Definition generated_empty_frame_validity_call
    (function_identifier frame_identifier frame_struct : AST.ident) :
    Clight.statement :=
  Clight.Scall None
    (Clight.Evar function_identifier
      (Ctypes.Tfunction
        ((generated_frame_stackpointer_frame_pointer_type frame_struct) :: nil)
        Ctypes.Tvoid AST.cc_default))
    ((Clight.Etempvar frame_identifier
        (generated_frame_stackpointer_frame_pointer_type frame_struct)) ::
     nil).

Theorem generated_frame_set_stackpointer_call_executes :
  forall (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (function_identifier : AST.ident) (function_block : Values.block)
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident)
    (frame_block : Values.block) (frame_offset : Integers.ptrofs)
    (field_block : Values.block) (field_offset : Integers.ptrofs)
    (stack_block : Values.block) (stack_offset : Integers.ptrofs),
    frame_identifier <> stack_pointer_identifier ->
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block = Some (AST.Gfun (Ctypes.Internal
      (generated_frame_set_stackpointer_helper_function frame_identifier
        stack_pointer_identifier frame_struct stackpointer_field))) ->
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr stack_block stack_offset) ->
    Clight.eval_lvalue ge Clight.empty_env
      (PTree.set stack_pointer_identifier
        (Values.Vptr stack_block stack_offset)
        (PTree.set frame_identifier
          (Values.Vptr frame_block frame_offset) (PTree.empty _)))
      initial_memory
      (generated_frame_stackpointer_lvalue frame_identifier frame_struct
        stackpointer_field) field_block field_offset Ctypes.Full ->
    Memory.Mem.storev AST.Mptr initial_memory
      (Values.Vptr field_block field_offset)
      (Values.Vptr stack_block stack_offset) = Some final_memory ->
    ClightBigstep.exec_stmt Clight.function_entry2 ge environment
      temporary_environment initial_memory
      (generated_frame_set_stackpointer_call function_identifier
        frame_identifier stack_pointer_identifier frame_struct)
      Events.E0 temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros ge environment temporary_environment initial_memory final_memory
    function_identifier function_block frame_identifier
    stack_pointer_identifier frame_struct stackpointer_field frame_block
    frame_offset field_block field_offset stack_block stack_offset
    Hdifferent Hnot_local Hsymbol Hdefinition Hframe Hstack Hfield Hstore.
  unfold generated_frame_set_stackpointer_call.
  eapply ClightBigstep.exec_Scall with
      (vf := Values.Vptr function_block Integers.Ptrofs.zero)
      (vargs := [Values.Vptr frame_block frame_offset;
                 Values.Vptr stack_block stack_offset])
      (f := Ctypes.Internal
        (generated_frame_set_stackpointer_helper_function frame_identifier
          stack_pointer_identifier frame_struct stackpointer_field))
      (t := Events.E0) (m' := final_memory) (vres := Values.Vundef).
  - reflexivity.
  - eapply Clight.eval_Elvalue.
    + apply Clight.eval_Evar_global.
      * exact Hnot_local.
      * exact Hsymbol.
    + apply Clight.deref_loc_reference. reflexivity.
  - eapply Clight.eval_Econs.
    + apply Clight.eval_Etempvar. exact Hframe.
    + reflexivity.
    + eapply Clight.eval_Econs.
      * apply Clight.eval_Etempvar. exact Hstack.
      * reflexivity.
      * apply Clight.eval_Enil.
  - rewrite Genv.find_funct_find_funct_ptr.
    rewrite Genv.find_funct_ptr_iff.
    exact Hdefinition.
  - reflexivity.
  - eapply ClightBigstep.eval_funcall_internal with
        (e := Clight.empty_env)
        (le1 := PTree.set stack_pointer_identifier
          (Values.Vptr stack_block stack_offset)
          (PTree.set frame_identifier
            (Values.Vptr frame_block frame_offset) (PTree.empty _)))
        (le2 := PTree.set stack_pointer_identifier
          (Values.Vptr stack_block stack_offset)
          (PTree.set frame_identifier
            (Values.Vptr frame_block frame_offset) (PTree.empty _)))
        (m1 := initial_memory) (m2 := final_memory)
        (out := ClightBigstep.Out_normal) (m3 := final_memory).
    + constructor; cbn.
      * constructor.
      * constructor.
        -- intros [Hequal | []]. exact (Hdifferent (eq_sym Hequal)).
        -- constructor.
           ++ intros [].
           ++ constructor.
      * unfold Coqlib.list_disjoint.
        intros x y Hx Hy. inversion Hy.
      * constructor.
      * reflexivity.
    + eapply generated_frame_set_stackpointer_helper_body_executes.
      * rewrite PTree.gso by exact Hdifferent.
        apply PTree.gss.
      * apply PTree.gss.
      * exact Hfield.
      * exact Hstore.
    + reflexivity.
    + reflexivity.
Qed.

Theorem generated_empty_frame_validity_call_executes :
  forall (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env) (memory : Memory.Mem.mem)
    (function_identifier : AST.ident) (function_block : Values.block)
    (frame_identifier frame_struct : AST.ident)
    (frame_block : Values.block) (frame_offset : Integers.ptrofs),
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block = Some (AST.Gfun (Ctypes.Internal
      (generated_empty_frame_validity_helper_function frame_identifier
        frame_struct))) ->
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    ClightBigstep.exec_stmt Clight.function_entry2 ge environment
      temporary_environment memory
      (generated_empty_frame_validity_call function_identifier
        frame_identifier frame_struct)
      Events.E0 temporary_environment memory ClightBigstep.Out_normal.
Proof.
  intros ge environment temporary_environment memory function_identifier
    function_block frame_identifier frame_struct frame_block frame_offset
    Hnot_local Hsymbol Hdefinition Hframe.
  unfold generated_empty_frame_validity_call.
  eapply ClightBigstep.exec_Scall with
      (vf := Values.Vptr function_block Integers.Ptrofs.zero)
      (vargs := [Values.Vptr frame_block frame_offset])
      (f := Ctypes.Internal
        (generated_empty_frame_validity_helper_function frame_identifier
          frame_struct))
      (t := Events.E0) (m' := memory) (vres := Values.Vundef).
  - reflexivity.
  - eapply Clight.eval_Elvalue.
    + apply Clight.eval_Evar_global.
      * exact Hnot_local.
      * exact Hsymbol.
    + apply Clight.deref_loc_reference. reflexivity.
  - eapply Clight.eval_Econs.
    + apply Clight.eval_Etempvar. exact Hframe.
    + reflexivity.
    + apply Clight.eval_Enil.
  - rewrite Genv.find_funct_find_funct_ptr.
    rewrite Genv.find_funct_ptr_iff.
    exact Hdefinition.
  - reflexivity.
  - eapply ClightBigstep.eval_funcall_internal with
        (e := Clight.empty_env)
        (le1 := PTree.set frame_identifier
          (Values.Vptr frame_block frame_offset) (PTree.empty _))
        (le2 := PTree.set frame_identifier
          (Values.Vptr frame_block frame_offset) (PTree.empty _))
        (m1 := memory) (m2 := memory)
        (out := ClightBigstep.Out_normal) (m3 := memory).
    + constructor; cbn.
      * constructor.
      * constructor.
        -- intros [].
        -- constructor.
      * unfold Coqlib.list_disjoint.
        intros x y Hx Hy. inversion Hy.
      * constructor.
      * reflexivity.
    + apply ClightBigstep.exec_Sskip.
    + reflexivity.
    + reflexivity.
Qed.

(** Frame publication is represented by the address of the concrete
    [frame->stackpointer] cell.  The source extractor decides whether a path
    leaves the cell untouched, publishes the entry pointer, or publishes the
    pointer after consuming the input.  The two executions may therefore end
    in different memories; only their cleanup-visible prefix is compared. *)
Inductive generated_unary_cleanup_frame_publication_kind : Type :=
  | GeneratedCleanupNoPublication
  | GeneratedCleanupPublishEntry
  | GeneratedCleanupPublishInputExcluded.

Inductive generated_unary_cleanup_frame_observation_kind : Type :=
  | GeneratedCleanupObserveEntry
  | GeneratedCleanupObserveInputExcluded.

(** A source-prefix projection keeps the exact generated pointer arithmetic
    and helper calls before cleanup.  The helper calls are inlined only after
    their independently compiled bodies have been bound to the field-store or
    empty-validity contracts above. *)
Definition generated_source_frame_publication_return
    (stack_pointer_identifier : AST.ident) : Clight.statement :=
  Clight.Sreturn (Some (Clight.Etempvar stack_pointer_identifier
    generated_frame_stackpointer_pointer_type)).

Definition generated_source_frame_publication_store
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident) : Clight.statement :=
  generated_frame_set_stackpointer_helper_body frame_identifier
    stack_pointer_identifier frame_struct stackpointer_field.

(** The generated interpreter writes [stack_pointer += -1], not the
    extensionally equivalent [stack_pointer -= 1].  Clight preserves that
    syntactic distinction as [Oadd] with a negated integer operand.  Keep the
    source spelling here so the source-prefix binding theorem is a literal
    equality with clightgen's AST, rather than an unproved normalization. *)
Definition generated_source_stack_pointer_negative_increment_expression
    (stack_pointer_identifier : AST.ident) : Clight.expr :=
  Clight.Ebinop Cop.Oadd
    (Clight.Etempvar stack_pointer_identifier
      generated_unary_stack_memory_pointer_type)
    (Clight.Eunop Cop.Oneg
      (Clight.Econst_int (Integers.Int.repr 1) Ctypes.type_int32s)
      Ctypes.type_int32s)
    generated_unary_stack_memory_pointer_type.

Theorem generated_source_stack_pointer_negative_increment_value :
  forall ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset,
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr block stack_pointer_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_source_stack_pointer_negative_increment_expression
        stack_pointer_identifier)
      (Values.Vptr block
        (generated_unary_stack_memory_top_offset stack_pointer_offset)).
Proof.
  intros ge environment temporary_environment memory
    stack_pointer_identifier block stack_pointer_offset Hstack_pointer.
  unfold generated_source_stack_pointer_negative_increment_expression.
  eapply Clight.eval_Ebinop.
  - apply Clight.eval_Etempvar. exact Hstack_pointer.
  - eapply Clight.eval_Eunop.
    + apply Clight.eval_Econst_int.
    + reflexivity.
  - unfold generated_unary_stack_memory_top_offset,
      generated_unary_stack_memory_stride,
      generated_unary_stack_memory_pointer_type.
    cbn.
    rewrite Integers.Ptrofs.sub_add_opp.
    f_equal.
Qed.

Definition generated_source_frame_publication_body
    (publication : generated_unary_cleanup_frame_publication_kind)
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident) : Clight.statement :=
  let publish := generated_source_frame_publication_store frame_identifier
    stack_pointer_identifier frame_struct stackpointer_field in
  let finish := generated_source_frame_publication_return
    stack_pointer_identifier in
  match publication with
  | GeneratedCleanupNoPublication => finish
  | GeneratedCleanupPublishEntry => Clight.Ssequence publish finish
  | GeneratedCleanupPublishInputExcluded =>
      Clight.Ssequence
        (Clight.Sset stack_pointer_identifier
          (generated_source_stack_pointer_negative_increment_expression
            stack_pointer_identifier))
        (Clight.Ssequence publish finish)
  end.

Definition generated_source_frame_publication_access_condition
    (publication : generated_unary_cleanup_frame_publication_kind)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident)
    (field_block stack_block : Values.block)
    (field_offset entry_stack_pointer_offset : Integers.ptrofs) : Prop :=
  let published_offset :=
    match publication with
    | GeneratedCleanupPublishInputExcluded =>
        generated_unary_stack_memory_top_offset entry_stack_pointer_offset
    | _ => entry_stack_pointer_offset
    end in
  let published_environment :=
    match publication with
    | GeneratedCleanupPublishInputExcluded =>
        PTree.set stack_pointer_identifier
          (Values.Vptr stack_block published_offset)
          temporary_environment
    | _ => temporary_environment
    end in
  match publication with
  | GeneratedCleanupNoPublication => final_memory = initial_memory
  | _ =>
      Clight.eval_lvalue ge environment published_environment initial_memory
        (generated_frame_stackpointer_lvalue frame_identifier frame_struct
          stackpointer_field) field_block field_offset Ctypes.Full /\
      Memory.Mem.storev AST.Mptr initial_memory
        (Values.Vptr field_block field_offset)
        (Values.Vptr stack_block published_offset) = Some final_memory
  end.

Theorem generated_source_frame_publication_body_executes :
  forall publication function_entry ge environment temporary_environment
    initial_memory final_memory frame_identifier stack_pointer_identifier
    frame_struct stackpointer_field frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset,
    frame_identifier <> stack_pointer_identifier ->
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_source_frame_publication_access_condition publication ge
      environment temporary_environment initial_memory final_memory
      frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field field_block stack_block field_offset
      entry_stack_pointer_offset ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory
        (generated_source_frame_publication_body publication
          frame_identifier stack_pointer_identifier frame_struct
          stackpointer_field)
        Events.E0 final_temporary_environment final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr stack_block
            (match publication with
             | GeneratedCleanupPublishInputExcluded =>
                 generated_unary_stack_memory_top_offset
                   entry_stack_pointer_offset
             | _ => entry_stack_pointer_offset
             end), generated_frame_stackpointer_pointer_type))) /\
      final_temporary_environment ! stack_pointer_identifier =
        Some (Values.Vptr stack_block
          (match publication with
           | GeneratedCleanupPublishInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           | _ => entry_stack_pointer_offset
           end)).
Proof.
  intros publication function_entry ge environment temporary_environment
    initial_memory final_memory frame_identifier stack_pointer_identifier
    frame_struct stackpointer_field frame_block frame_offset field_block
    field_offset stack_block entry_stack_pointer_offset Hdifferent Hframe
    Hstack Haccess.
  destruct publication; cbn in Haccess |- *.
  - subst final_memory. exists temporary_environment. split.
    + apply ClightBigstep.exec_Sreturn_some.
      apply Clight.eval_Etempvar. exact Hstack.
    + exact Hstack.
  - destruct Haccess as [Hfield Hstore].
    exists temporary_environment. split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * eapply generated_frame_set_stackpointer_helper_body_executes;
          eassumption.
      * apply ClightBigstep.exec_Sreturn_some.
        apply Clight.eval_Etempvar. exact Hstack.
    + exact Hstack.
  - destruct Haccess as [Hfield Hstore].
    exists (PTree.set stack_pointer_identifier
      (Values.Vptr stack_block
        (generated_unary_stack_memory_top_offset
          entry_stack_pointer_offset)) temporary_environment).
    split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply generated_source_stack_pointer_negative_increment_value.
        exact Hstack.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- eapply generated_frame_set_stackpointer_helper_body_executes.
           ++ rewrite PTree.gso by congruence. exact Hframe.
           ++ apply PTree.gss.
           ++ exact Hfield.
           ++ exact Hstore.
        -- apply ClightBigstep.exec_Sreturn_some.
           apply Clight.eval_Etempvar. apply PTree.gss.
    + apply PTree.gss.
Qed.

(** The source-facing variant below keeps the helper calls in the prefix.
    Unlike [generated_source_frame_publication_body], it therefore describes
    the Clight AST emitted from the original CPython call sites rather than an
    already-inlined helper body. *)
Definition generated_source_frame_publication_call_finish
    (validity_identifier : option AST.ident)
    (frame_identifier stack_pointer_identifier frame_struct : AST.ident) :
    Clight.statement :=
  let finish := generated_source_frame_publication_return
    stack_pointer_identifier in
  match validity_identifier with
  | None => finish
  | Some function_identifier =>
      Clight.Ssequence
        (generated_empty_frame_validity_call function_identifier
          frame_identifier frame_struct)
        finish
  end.

Definition generated_source_frame_validity_call_support
    (validity_identifier : option AST.ident)
    (ge : Clight.genv) (environment : Clight.env)
    (frame_identifier frame_struct : AST.ident) : Prop :=
  match validity_identifier with
  | None => True
  | Some function_identifier =>
      exists function_block,
        environment ! function_identifier = None /\
        Genv.find_symbol ge function_identifier = Some function_block /\
        Genv.find_def ge function_block =
          Some (AST.Gfun (Ctypes.Internal
            (generated_empty_frame_validity_helper_function
              frame_identifier frame_struct)))
  end.

Theorem generated_source_frame_validity_call_support_some :
  forall (ge : Clight.genv) (environment : Clight.env)
    function_identifier (function_block : Values.block)
    frame_identifier frame_struct,
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block =
      Some (AST.Gfun (Ctypes.Internal
        (generated_empty_frame_validity_helper_function
          frame_identifier frame_struct))) ->
    generated_source_frame_validity_call_support
      (Some function_identifier) ge environment frame_identifier
      frame_struct.
Proof.
  intros ge environment function_identifier function_block
    frame_identifier frame_struct Hnot_local Hsymbol Hdefinition.
  cbn. exists function_block. repeat split; assumption.
Qed.

Definition generated_source_frame_publication_call_body
    (publication : generated_unary_cleanup_frame_publication_kind)
    (setter_identifier : AST.ident)
    (validity_identifier : option AST.ident)
    (frame_identifier stack_pointer_identifier frame_struct : AST.ident) :
    Clight.statement :=
  let publish := generated_frame_set_stackpointer_call setter_identifier
    frame_identifier stack_pointer_identifier frame_struct in
  let finish := generated_source_frame_publication_call_finish
    validity_identifier frame_identifier stack_pointer_identifier
    frame_struct in
  match publication with
  | GeneratedCleanupNoPublication =>
      generated_source_frame_publication_return stack_pointer_identifier
  | GeneratedCleanupPublishEntry => Clight.Ssequence publish finish
  | GeneratedCleanupPublishInputExcluded =>
      Clight.Ssequence
        (Clight.Sset stack_pointer_identifier
          (generated_source_stack_pointer_negative_increment_expression
            stack_pointer_identifier))
        (Clight.Ssequence publish finish)
  end.

Definition generated_source_frame_publication_call_access_condition
    (publication : generated_unary_cleanup_frame_publication_kind)
    (ge : Clight.genv) (initial_memory final_memory : Memory.Mem.mem)
    (frame_identifier stack_pointer_identifier frame_struct
      stackpointer_field : AST.ident)
    (frame_block field_block stack_block : Values.block)
    (frame_offset field_offset entry_stack_pointer_offset :
      Integers.ptrofs) : Prop :=
  let published_offset :=
    match publication with
    | GeneratedCleanupPublishInputExcluded =>
        generated_unary_stack_memory_top_offset entry_stack_pointer_offset
    | _ => entry_stack_pointer_offset
    end in
  match publication with
  | GeneratedCleanupNoPublication => final_memory = initial_memory
  | _ =>
      Clight.eval_lvalue ge Clight.empty_env
        (PTree.set stack_pointer_identifier
          (Values.Vptr stack_block published_offset)
          (PTree.set frame_identifier
            (Values.Vptr frame_block frame_offset) (PTree.empty _)))
        initial_memory
        (generated_frame_stackpointer_lvalue frame_identifier frame_struct
          stackpointer_field) field_block field_offset Ctypes.Full /\
      Memory.Mem.storev AST.Mptr initial_memory
        (Values.Vptr field_block field_offset)
        (Values.Vptr stack_block published_offset) = Some final_memory
  end.

Theorem generated_source_frame_publication_call_finish_executes :
  forall validity_identifier ge environment temporary_environment memory
    frame_identifier stack_pointer_identifier frame_struct frame_block
    frame_offset stack_block stack_offset,
    generated_source_frame_validity_call_support validity_identifier ge
      environment frame_identifier frame_struct ->
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr stack_block stack_offset) ->
    ClightBigstep.exec_stmt Clight.function_entry2 ge environment
      temporary_environment memory
      (generated_source_frame_publication_call_finish validity_identifier
        frame_identifier stack_pointer_identifier frame_struct)
      Events.E0 temporary_environment memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr stack_block stack_offset,
          generated_frame_stackpointer_pointer_type))).
Proof.
  intros validity_identifier ge environment temporary_environment memory
    frame_identifier stack_pointer_identifier frame_struct frame_block
    frame_offset stack_block stack_offset Hsupport Hframe Hstack.
  destruct validity_identifier as [function_identifier |]; cbn in *.
  - destruct Hsupport as
      (function_block & Hnot_local & Hsymbol & Hdefinition).
    eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
    + eapply generated_empty_frame_validity_call_executes;
        eassumption.
    + apply ClightBigstep.exec_Sreturn_some.
      apply Clight.eval_Etempvar. exact Hstack.
  - apply ClightBigstep.exec_Sreturn_some.
    apply Clight.eval_Etempvar. exact Hstack.
Qed.

Theorem generated_source_frame_publication_call_body_executes :
  forall publication (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    setter_identifier (setter_block : Values.block)
    validity_identifier frame_identifier stack_pointer_identifier
    frame_struct stackpointer_field (frame_block : Values.block)
    (frame_offset : Integers.ptrofs) (field_block : Values.block)
    (field_offset : Integers.ptrofs) (stack_block : Values.block)
    (entry_stack_pointer_offset : Integers.ptrofs),
    frame_identifier <> stack_pointer_identifier ->
    environment ! setter_identifier = None ->
    Genv.find_symbol ge setter_identifier = Some setter_block ->
    Genv.find_def ge setter_block = Some (AST.Gfun (Ctypes.Internal
      (generated_frame_set_stackpointer_helper_function frame_identifier
        stack_pointer_identifier frame_struct stackpointer_field))) ->
    generated_source_frame_validity_call_support validity_identifier ge
      environment frame_identifier frame_struct ->
    temporary_environment ! frame_identifier =
      Some (Values.Vptr frame_block frame_offset) ->
    temporary_environment ! stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_source_frame_publication_call_access_condition publication ge
      initial_memory final_memory frame_identifier stack_pointer_identifier
      frame_struct stackpointer_field frame_block field_block stack_block
      frame_offset field_offset entry_stack_pointer_offset ->
    exists final_temporary_environment,
      ClightBigstep.exec_stmt Clight.function_entry2 ge environment
        temporary_environment initial_memory
        (generated_source_frame_publication_call_body publication
          setter_identifier validity_identifier frame_identifier
          stack_pointer_identifier frame_struct)
        Events.E0 final_temporary_environment final_memory
        (ClightBigstep.Out_return
          (Some (Values.Vptr stack_block
            (match publication with
             | GeneratedCleanupPublishInputExcluded =>
                 generated_unary_stack_memory_top_offset
                   entry_stack_pointer_offset
             | _ => entry_stack_pointer_offset
             end), generated_frame_stackpointer_pointer_type))) /\
      final_temporary_environment ! stack_pointer_identifier =
        Some (Values.Vptr stack_block
          (match publication with
           | GeneratedCleanupPublishInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           | _ => entry_stack_pointer_offset
           end)).
Proof.
  intros publication ge environment temporary_environment initial_memory
    final_memory setter_identifier setter_block validity_identifier
    frame_identifier stack_pointer_identifier frame_struct
    stackpointer_field frame_block frame_offset field_block field_offset
    stack_block entry_stack_pointer_offset Hdifferent Hsetter_local
    Hsetter_symbol Hsetter_definition Hvalidity Hframe Hstack Haccess.
  destruct publication; cbn in Haccess |- *.
  - subst final_memory. exists temporary_environment. split.
    + apply ClightBigstep.exec_Sreturn_some.
      apply Clight.eval_Etempvar. exact Hstack.
    + exact Hstack.
  - destruct Haccess as [Hfield Hstore].
    exists temporary_environment. split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * eapply generated_frame_set_stackpointer_call_executes
          with (function_block := setter_block); eassumption.
      * eapply generated_source_frame_publication_call_finish_executes;
          eassumption.
    + exact Hstack.
  - destruct Haccess as [Hfield Hstore].
    set (published_offset :=
      generated_unary_stack_memory_top_offset
        entry_stack_pointer_offset).
    exists (PTree.set stack_pointer_identifier
      (Values.Vptr stack_block published_offset) temporary_environment).
    split.
    + eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
      * apply ClightBigstep.exec_Sset.
        apply generated_source_stack_pointer_negative_increment_value.
        exact Hstack.
      * eapply ClightBigstep.exec_Sseq_1 with
          (t1 := Events.E0) (t2 := Events.E0).
        -- eapply generated_frame_set_stackpointer_call_executes
             with (function_block := setter_block).
           ++ exact Hdifferent.
           ++ exact Hsetter_local.
           ++ exact Hsetter_symbol.
           ++ exact Hsetter_definition.
           ++ rewrite PTree.gso by exact Hdifferent. exact Hframe.
           ++ apply PTree.gss.
           ++ exact Hfield.
           ++ exact Hstore.
        -- eapply generated_source_frame_publication_call_finish_executes.
           ++ exact Hvalidity.
           ++ rewrite PTree.gso by exact Hdifferent. exact Hframe.
           ++ apply PTree.gss.
    + apply PTree.gss.
Qed.

Definition generated_unary_cleanup_frame_cell_pointer_type : Ctypes.type :=
  Ctypes.Tpointer generated_unary_stack_memory_pointer_type Ctypes.noattr.

Definition generated_unary_cleanup_frame_cell_lvalue
    (frame_cell_identifier : AST.ident) : Clight.expr :=
  Clight.Ederef
    (Clight.Etempvar frame_cell_identifier
      generated_unary_cleanup_frame_cell_pointer_type)
    generated_unary_stack_memory_pointer_type.

Definition generated_unary_cleanup_frame_published_expression
    (publication : generated_unary_cleanup_frame_publication_kind)
    (entry_stack_pointer_identifier : AST.ident) : Clight.expr :=
  match publication with
  | GeneratedCleanupNoPublication =>
      Clight.Etempvar entry_stack_pointer_identifier
        generated_unary_stack_memory_pointer_type
  | GeneratedCleanupPublishEntry =>
      Clight.Etempvar entry_stack_pointer_identifier
        generated_unary_stack_memory_pointer_type
  | GeneratedCleanupPublishInputExcluded =>
      generated_unary_stack_memory_pop_expression
        entry_stack_pointer_identifier
  end.

Definition generated_unary_cleanup_frame_observation_expression
    (observation : generated_unary_cleanup_frame_observation_kind)
    (entry_stack_pointer_identifier : AST.ident) : Clight.expr :=
  match observation with
  | GeneratedCleanupObserveEntry =>
      Clight.Etempvar entry_stack_pointer_identifier
        generated_unary_stack_memory_pointer_type
  | GeneratedCleanupObserveInputExcluded =>
      generated_unary_stack_memory_pop_expression
        entry_stack_pointer_identifier
  end.

Definition generated_unary_cleanup_frame_publication_body
    (publication : generated_unary_cleanup_frame_publication_kind)
    (observation : generated_unary_cleanup_frame_observation_kind)
    (frame_cell_identifier entry_stack_pointer_identifier : AST.ident) :
    Clight.statement :=
  let return_observation := Clight.Sreturn (Some
    (generated_unary_cleanup_frame_observation_expression observation
      entry_stack_pointer_identifier)) in
  match publication with
  | GeneratedCleanupNoPublication => return_observation
  | _ =>
      Clight.Ssequence
        (Clight.Sassign
          (generated_unary_cleanup_frame_cell_lvalue
            frame_cell_identifier)
          (generated_unary_cleanup_frame_published_expression publication
            entry_stack_pointer_identifier))
        return_observation
  end.

Definition generated_unary_cleanup_frame_publication_access_condition
    (publication : generated_unary_cleanup_frame_publication_kind)
    (initial_memory final_memory : Memory.Mem.mem)
    (frame_cell_block stack_block : Values.block)
    (frame_cell_offset entry_stack_pointer_offset : Integers.ptrofs) : Prop :=
  match publication with
  | GeneratedCleanupNoPublication => final_memory = initial_memory
  | GeneratedCleanupPublishEntry =>
      Memory.Mem.storev AST.Mptr initial_memory
        (Values.Vptr frame_cell_block frame_cell_offset)
        (Values.Vptr stack_block entry_stack_pointer_offset) =
      Some final_memory
  | GeneratedCleanupPublishInputExcluded =>
      Memory.Mem.storev AST.Mptr initial_memory
        (Values.Vptr frame_cell_block frame_cell_offset)
        (Values.Vptr stack_block
          (generated_unary_stack_memory_top_offset
            entry_stack_pointer_offset)) =
      Some final_memory
  end.

Theorem generated_unary_cleanup_frame_cell_lvalue_executes :
  forall ge environment temporary_environment memory
    frame_cell_identifier frame_cell_block frame_cell_offset,
    temporary_environment ! frame_cell_identifier =
      Some (Values.Vptr frame_cell_block frame_cell_offset) ->
    Clight.eval_lvalue ge environment temporary_environment memory
      (generated_unary_cleanup_frame_cell_lvalue frame_cell_identifier)
      frame_cell_block frame_cell_offset Ctypes.Full.
Proof.
  intros ge environment temporary_environment memory
    frame_cell_identifier frame_cell_block frame_cell_offset Hframe_cell.
  unfold generated_unary_cleanup_frame_cell_lvalue.
  apply Clight.eval_Ederef.
  apply Clight.eval_Etempvar.
  exact Hframe_cell.
Qed.

Theorem generated_unary_cleanup_frame_published_expression_value :
  forall publication ge environment temporary_environment memory
    entry_stack_pointer_identifier stack_block entry_stack_pointer_offset,
    temporary_environment ! entry_stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_unary_cleanup_frame_published_expression publication
        entry_stack_pointer_identifier)
      (Values.Vptr stack_block
        (match publication with
         | GeneratedCleanupPublishInputExcluded =>
             generated_unary_stack_memory_top_offset
               entry_stack_pointer_offset
         | _ => entry_stack_pointer_offset
         end)).
Proof.
  intros publication ge environment temporary_environment memory
    entry_stack_pointer_identifier stack_block entry_stack_pointer_offset
    Hentry.
  destruct publication; cbn.
  - apply Clight.eval_Etempvar. exact Hentry.
  - apply Clight.eval_Etempvar. exact Hentry.
  - apply generated_unary_stack_memory_pop_expression_value.
    exact Hentry.
Qed.

Theorem generated_unary_cleanup_frame_observation_expression_value :
  forall observation ge environment temporary_environment memory
    entry_stack_pointer_identifier stack_block entry_stack_pointer_offset,
    temporary_environment ! entry_stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (generated_unary_cleanup_frame_observation_expression observation
        entry_stack_pointer_identifier)
      (Values.Vptr stack_block
        (match observation with
         | GeneratedCleanupObserveEntry => entry_stack_pointer_offset
         | GeneratedCleanupObserveInputExcluded =>
             generated_unary_stack_memory_top_offset
               entry_stack_pointer_offset
         end)).
Proof.
  intros observation ge environment temporary_environment memory
    entry_stack_pointer_identifier stack_block entry_stack_pointer_offset
    Hentry.
  destruct observation; cbn.
  - apply Clight.eval_Etempvar. exact Hentry.
  - apply generated_unary_stack_memory_pop_expression_value.
    exact Hentry.
Qed.

Theorem generated_unary_cleanup_frame_observation_return_executes :
  forall observation function_entry ge environment temporary_environment
    memory entry_stack_pointer_identifier stack_block
    entry_stack_pointer_offset,
    temporary_environment ! entry_stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (Clight.Sreturn (Some
        (generated_unary_cleanup_frame_observation_expression observation
          entry_stack_pointer_identifier)))
      Events.E0 temporary_environment memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr stack_block
          (match observation with
           | GeneratedCleanupObserveEntry => entry_stack_pointer_offset
           | GeneratedCleanupObserveInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           end), generated_unary_stack_memory_pointer_type))).
Proof.
  intros observation function_entry ge environment temporary_environment
    memory entry_stack_pointer_identifier stack_block
    entry_stack_pointer_offset Hentry.
  destruct observation; cbn.
  - apply ClightBigstep.exec_Sreturn_some.
    apply Clight.eval_Etempvar. exact Hentry.
  - apply ClightBigstep.exec_Sreturn_some.
    apply generated_unary_stack_memory_pop_expression_value.
    exact Hentry.
Qed.

Theorem generated_unary_cleanup_frame_publication_body_executes :
  forall publication observation function_entry ge environment
    temporary_environment initial_memory final_memory
    frame_cell_identifier entry_stack_pointer_identifier
    frame_cell_block stack_block frame_cell_offset entry_stack_pointer_offset,
    temporary_environment ! frame_cell_identifier =
      Some (Values.Vptr frame_cell_block frame_cell_offset) ->
    temporary_environment ! entry_stack_pointer_identifier =
      Some (Values.Vptr stack_block entry_stack_pointer_offset) ->
    generated_unary_cleanup_frame_publication_access_condition publication
      initial_memory final_memory frame_cell_block stack_block
      frame_cell_offset entry_stack_pointer_offset ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (generated_unary_cleanup_frame_publication_body publication observation
        frame_cell_identifier entry_stack_pointer_identifier)
      Events.E0 temporary_environment final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vptr stack_block
          (match observation with
           | GeneratedCleanupObserveEntry => entry_stack_pointer_offset
           | GeneratedCleanupObserveInputExcluded =>
               generated_unary_stack_memory_top_offset
                 entry_stack_pointer_offset
           end), generated_unary_stack_memory_pointer_type))).
Proof.
  intros publication observation function_entry ge environment
    temporary_environment initial_memory final_memory
    frame_cell_identifier entry_stack_pointer_identifier
    frame_cell_block stack_block frame_cell_offset entry_stack_pointer_offset
    Hframe_cell Hentry Haccess.
  destruct publication; cbn in Haccess |- *.
  - subst final_memory.
    apply generated_unary_cleanup_frame_observation_return_executes.
    exact Hentry.
  - eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + eapply ClightBigstep.exec_Sassign with
        (v2 := Values.Vptr stack_block entry_stack_pointer_offset)
        (v := Values.Vptr stack_block entry_stack_pointer_offset).
      * apply generated_unary_cleanup_frame_cell_lvalue_executes.
        exact Hframe_cell.
      * apply Clight.eval_Etempvar. exact Hentry.
      * reflexivity.
      * eapply Clight.assign_loc_value with (chunk := AST.Mptr).
        -- reflexivity.
        -- exact Haccess.
    + apply generated_unary_cleanup_frame_observation_return_executes.
      exact Hentry.
  - eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + eapply ClightBigstep.exec_Sassign with
        (v2 := Values.Vptr stack_block
          (generated_unary_stack_memory_top_offset
            entry_stack_pointer_offset))
        (v := Values.Vptr stack_block
          (generated_unary_stack_memory_top_offset
            entry_stack_pointer_offset)).
      * apply generated_unary_cleanup_frame_cell_lvalue_executes.
        exact Hframe_cell.
      * apply generated_unary_stack_memory_pop_expression_value.
        exact Hentry.
      * reflexivity.
      * eapply Clight.assign_loc_value with (chunk := AST.Mptr).
        -- reflexivity.
        -- exact Haccess.
    + apply generated_unary_cleanup_frame_observation_return_executes.
      exact Hentry.
Qed.

(** Cleanup can inspect the live prefix published through the interpreter
    frame.  A canonical Boolean stack reference is globally rooted and carries
    the non-refcounted ownership tag, so the observation quotient removes that
    one root before comparing the published prefixes. *)
Inductive generated_unary_cleanup_frame_live_top : Type :=
  | GeneratedCleanupInputExcluded
  | GeneratedCleanupCanonicalImmortalBooleanRoot.

Definition generated_unary_cleanup_frame_observation_offset
    (published_offset : Integers.ptrofs)
    (live_top : generated_unary_cleanup_frame_live_top) :
    Integers.ptrofs :=
  match live_top with
  | GeneratedCleanupInputExcluded => published_offset
  | GeneratedCleanupCanonicalImmortalBooleanRoot =>
      generated_unary_stack_memory_top_offset published_offset
  end.

Theorem generated_unary_cleanup_frame_root_extension_normalization :
  forall entry_stack_pointer_offset,
    generated_unary_cleanup_frame_observation_offset
      entry_stack_pointer_offset
      GeneratedCleanupCanonicalImmortalBooleanRoot =
    generated_unary_cleanup_frame_observation_offset
      (generated_unary_stack_memory_top_offset
        entry_stack_pointer_offset)
      GeneratedCleanupInputExcluded.
Proof. reflexivity. Qed.

Theorem generated_unary_cleanup_frame_popped_prefix_normalization :
  forall entry_stack_pointer_offset,
    generated_unary_cleanup_frame_observation_offset
      (generated_unary_stack_memory_top_offset
        entry_stack_pointer_offset)
      GeneratedCleanupInputExcluded =
    generated_unary_stack_memory_top_offset entry_stack_pointer_offset.
Proof. reflexivity. Qed.

(** A nonpublishing specialized cleanup and a generic cleanup that publishes
    the interpreter frame expose different inputs to an externally replaceable
    callback.  The callback's concrete C implementation remains outside this
    common model; only its ability to distinguish those two publication states
    is represented. *)
Inductive generated_cleanup_frame_publication : Type :=
  | GeneratedCleanupFrameUnpublished
  | GeneratedCleanupFramePublished.

Definition generated_cleanup_callback_publication_of_frame_kind
    (publication : generated_unary_cleanup_frame_publication_kind) :
    generated_cleanup_frame_publication :=
  match publication with
  | GeneratedCleanupNoPublication => GeneratedCleanupFrameUnpublished
  | GeneratedCleanupPublishEntry
  | GeneratedCleanupPublishInputExcluded => GeneratedCleanupFramePublished
  end.

Definition generated_cleanup_callback_observer : Type :=
  generated_cleanup_frame_publication -> bool.

Definition generated_cleanup_callback_noninterference
    (callback : generated_cleanup_callback_observer) : Prop :=
  callback GeneratedCleanupFrameUnpublished =
  callback GeneratedCleanupFramePublished.

(** A runtime policy may establish noninterference, for example by making the
    callback's selected observation independent of frame publication. *)
Theorem generated_cleanup_private_callback_noninterference :
  forall observation,
    generated_cleanup_callback_noninterference
      (fun _ => observation).
Proof. intros observation. reflexivity. Qed.

Definition generated_cleanup_frame_observing_callback
    (publication : generated_cleanup_frame_publication) : bool :=
  match publication with
  | GeneratedCleanupFrameUnpublished => false
  | GeneratedCleanupFramePublished => true
  end.

(** Source-level mutability makes unconditional noninterference unavailable:
    this callback distinguishes exactly the publication difference. *)
Theorem generated_cleanup_frame_observing_callback_counterexample :
  ~ generated_cleanup_callback_noninterference
      generated_cleanup_frame_observing_callback.
Proof. cbn. discriminate. Qed.

Theorem generated_cleanup_callback_conditional_agreement :
  forall callback,
    generated_cleanup_callback_noninterference callback ->
    callback GeneratedCleanupFrameUnpublished =
    callback GeneratedCleanupFramePublished.
Proof. intros callback Hnoninterference. exact Hnoninterference. Qed.

(** This is the bridge consumed by generated proofs.  Its first two premises
    are discharged by the CompCert certificate for the selected fast and
    generic frame-publication bodies; only callback noninterference remains a
    runtime policy premise. *)
Theorem generated_cleanup_callback_frame_kind_agreement :
  forall callback fast_publication generic_publication,
    generated_cleanup_callback_publication_of_frame_kind fast_publication =
      GeneratedCleanupFrameUnpublished ->
    generated_cleanup_callback_publication_of_frame_kind
      generic_publication = GeneratedCleanupFramePublished ->
    generated_cleanup_callback_noninterference callback ->
    callback
        (generated_cleanup_callback_publication_of_frame_kind
          fast_publication) =
      callback
        (generated_cleanup_callback_publication_of_frame_kind
          generic_publication).
Proof.
  intros callback fast_publication generic_publication
    Hfast Hgeneric Hnoninterference.
  rewrite Hfast, Hgeneric. exact Hnoninterference.
Qed.

(** A generated cleanup call site is kept at the Clight call boundary.  The
    source certificate supplies two different global identifiers, while the
    compiled helper certificate establishes that both identifiers resolve to
    the same internal function.  No refcount or deallocator denotation is
    assigned here. *)
Definition generated_stackref_cleanup_value_type
    (stackref_struct : AST.ident) : Ctypes.type :=
  Ctypes.Tstruct stackref_struct Ctypes.noattr.

Definition generated_stackref_cleanup_function_type
    (stackref_struct : AST.ident) : Ctypes.type :=
  Ctypes.Tfunction
    ((generated_stackref_cleanup_value_type stackref_struct) :: nil)
    Ctypes.Tvoid AST.cc_default.

Definition generated_stackref_cleanup_call
    (function_identifier value_identifier stackref_struct : AST.ident) :
    Clight.statement :=
  Clight.Scall None
    (Clight.Evar function_identifier
      (generated_stackref_cleanup_function_type stackref_struct))
    ((Clight.Evar value_identifier
       (generated_stackref_cleanup_value_type stackref_struct)) :: nil).

Definition generated_stackref_cleanup_source_call_body
    (function_identifier value_identifier stackref_struct : AST.ident) :
    Clight.statement :=
  Clight.Ssequence
    (Clight.Sassign
      (Clight.Evar value_identifier
        (generated_stackref_cleanup_value_type stackref_struct))
      (Clight.Etempvar value_identifier
        (generated_stackref_cleanup_value_type stackref_struct)))
    (generated_stackref_cleanup_call function_identifier value_identifier
      stackref_struct).

Theorem generated_stackref_cleanup_call_executes :
  forall function_entry (ge : Clight.genv) environment
    temporary_environment initial_memory final_memory function_identifier
    (function_block : Values.block) helper_function value_identifier
    stackref_struct argument_values trace result_value,
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    Clight.eval_exprlist ge environment temporary_environment initial_memory
      ((Clight.Evar value_identifier
        (generated_stackref_cleanup_value_type stackref_struct)) :: nil)
      ((generated_stackref_cleanup_value_type stackref_struct) :: nil)
      argument_values ->
    Clight.type_of_fundef (Ctypes.Internal helper_function) =
      generated_stackref_cleanup_function_type stackref_struct ->
    ClightBigstep.eval_funcall function_entry ge initial_memory
      (Ctypes.Internal helper_function) argument_values trace final_memory
      result_value ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (generated_stackref_cleanup_call function_identifier value_identifier
        stackref_struct)
      trace temporary_environment final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    final_memory function_identifier function_block helper_function
    value_identifier stackref_struct argument_values trace result_value
    Hnot_local Hsymbol Hdefinition Harguments Htype Hcall.
  unfold generated_stackref_cleanup_call.
  eapply ClightBigstep.exec_Scall with
      (vf := Values.Vptr function_block Integers.Ptrofs.zero)
      (vargs := argument_values)
      (f := Ctypes.Internal helper_function)
      (t := trace) (m' := final_memory) (vres := result_value).
  - reflexivity.
  - eapply Clight.eval_Elvalue.
    + apply Clight.eval_Evar_global.
      * exact Hnot_local.
      * exact Hsymbol.
    + apply Clight.deref_loc_reference. reflexivity.
  - exact Harguments.
  - rewrite Genv.find_funct_find_funct_ptr.
    rewrite Genv.find_funct_ptr_iff.
    exact Hdefinition.
  - exact Htype.
  - exact Hcall.
Qed.

Lemma generated_global_function_expression_value :
  forall (ge : Clight.genv) environment temporary_environment memory
    function_identifier (function_block : Values.block) argument_types
    result_type calling_convention value,
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Clight.eval_expr ge environment temporary_environment memory
      (Clight.Evar function_identifier
        (Ctypes.Tfunction argument_types result_type calling_convention))
      value ->
    value = Values.Vptr function_block Integers.Ptrofs.zero.
Proof.
  intros ge environment temporary_environment memory function_identifier
    function_block argument_types result_type calling_convention value
    Hnot_local Hsymbol Hevaluation.
  Coqlib.inv Hevaluation.
  Coqlib.inv H.
  all: try congruence.
  match goal with
  | Hfound : ?lookup = Some ?found_block,
    Hexpected : ?lookup = Some function_block |- _ =>
      rewrite Hexpected in Hfound; inversion Hfound; subst found_block
  end.
  match goal with
  | Hderef : Clight.deref_loc _ _ _ _ _ value |- _ =>
      cbn in Hderef; Coqlib.inv Hderef
  end.
  all: cbn in *; try discriminate; reflexivity.
Qed.

(** Unlike the coexecution lemma below, this theorem starts from an arbitrary
    execution on either side.  Resolving both global identifiers to one
    internal helper lets the exact same helper execution reconstruct the
    other call, giving equality of all Clight statement observations. *)
Theorem generated_stackref_cleanup_calls_observationally_equivalent :
  forall function_entry (ge : Clight.genv) environment
    temporary_environment initial_memory fast_identifier generic_identifier
    (fast_block generic_block : Values.block) helper_function
    value_identifier stackref_struct trace final_temporary_environment
    final_memory outcome,
    environment ! fast_identifier = None ->
    environment ! generic_identifier = None ->
    Genv.find_symbol ge fast_identifier = Some fast_block ->
    Genv.find_symbol ge generic_identifier = Some generic_block ->
    Genv.find_def ge fast_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    Genv.find_def ge generic_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_call fast_identifier value_identifier
        stackref_struct)
      environment temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_call generic_identifier value_identifier
        stackref_struct)
      environment temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    fast_identifier generic_identifier fast_block generic_block
    helper_function value_identifier stackref_struct trace
    final_temporary_environment final_memory outcome Hfast_local
    Hgeneric_local Hfast_symbol Hgeneric_symbol Hfast_definition
    Hgeneric_definition.
  split; intro Hexecution.
  - unfold identical_action_execution,
      generated_stackref_cleanup_call in Hexecution.
    Coqlib.inv Hexecution.
    match goal with
    | Hclass : Cop.classify_fun _ = Cop.fun_case_f _ _ _ |- _ =>
        cbn in Hclass; inversion Hclass; subst
    end.
    cbn.
    unfold generated_stackref_cleanup_function_type in H3.
    assert (Hvalue : vf =
      Values.Vptr fast_block Integers.Ptrofs.zero) by
      (exact (generated_global_function_expression_value ge environment
        temporary_environment initial_memory fast_identifier fast_block
        ((generated_stackref_cleanup_value_type stackref_struct) :: nil)
        Ctypes.Tvoid AST.cc_default vf Hfast_local Hfast_symbol H3)).
    subst vf.
    rewrite Genv.find_funct_find_funct_ptr in H8.
    rewrite Genv.find_funct_ptr_iff in H8.
    rewrite Hfast_definition in H8.
    inversion H8; subst f.
    unfold identical_action_execution.
    eapply generated_stackref_cleanup_call_executes; eassumption.
  - unfold identical_action_execution,
      generated_stackref_cleanup_call in Hexecution.
    Coqlib.inv Hexecution.
    match goal with
    | Hclass : Cop.classify_fun _ = Cop.fun_case_f _ _ _ |- _ =>
        cbn in Hclass; inversion Hclass; subst
    end.
    cbn.
    unfold generated_stackref_cleanup_function_type in H3.
    assert (Hvalue : vf =
      Values.Vptr generic_block Integers.Ptrofs.zero) by
      (exact (generated_global_function_expression_value ge environment
        temporary_environment initial_memory generic_identifier generic_block
        ((generated_stackref_cleanup_value_type stackref_struct) :: nil)
        Ctypes.Tvoid AST.cc_default vf Hgeneric_local Hgeneric_symbol H3)).
    subst vf.
    rewrite Genv.find_funct_find_funct_ptr in H8.
    rewrite Genv.find_funct_ptr_iff in H8.
    rewrite Hgeneric_definition in H8.
    inversion H8; subst f.
    unfold identical_action_execution.
    eapply generated_stackref_cleanup_call_executes; eassumption.
Qed.

Lemma generated_stackref_cleanup_parameter_copy_is_normal :
  forall function_entry (ge : Clight.genv) environment
    temporary_environment initial_memory value_identifier stackref_struct
    trace final_temporary_environment final_memory outcome,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (Clight.Sassign
        (Clight.Evar value_identifier
          (generated_stackref_cleanup_value_type stackref_struct))
        (Clight.Etempvar value_identifier
          (generated_stackref_cleanup_value_type stackref_struct)))
      trace final_temporary_environment final_memory outcome ->
    trace = Events.E0 /\
    final_temporary_environment = temporary_environment /\
    outcome = ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    value_identifier stackref_struct trace final_temporary_environment
    final_memory outcome Hexecution.
  Coqlib.inv Hexecution. auto.
Qed.

Theorem
    generated_stackref_cleanup_source_call_bodies_observationally_equivalent :
  forall function_entry (ge : Clight.genv) environment
    temporary_environment initial_memory fast_identifier generic_identifier
    (fast_block generic_block : Values.block) helper_function
    value_identifier stackref_struct trace final_temporary_environment
    final_memory outcome,
    environment ! fast_identifier = None ->
    environment ! generic_identifier = None ->
    Genv.find_symbol ge fast_identifier = Some fast_block ->
    Genv.find_symbol ge generic_identifier = Some generic_block ->
    Genv.find_def ge fast_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    Genv.find_def ge generic_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_source_call_body fast_identifier
        value_identifier stackref_struct)
      environment temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome <->
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_source_call_body generic_identifier
        value_identifier stackref_struct)
      environment temporary_environment initial_memory trace
      final_temporary_environment final_memory outcome.
Proof.
  intros function_entry ge environment temporary_environment initial_memory
    fast_identifier generic_identifier fast_block generic_block
    helper_function value_identifier stackref_struct trace
    final_temporary_environment final_memory outcome Hfast_local
    Hgeneric_local Hfast_symbol Hgeneric_symbol Hfast_definition
    Hgeneric_definition.
  assert (Hcalls : forall call_temporary_environment call_initial_memory
    call_trace call_final_temporary_environment call_final_memory
    call_outcome,
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_call fast_identifier value_identifier
        stackref_struct)
      environment call_temporary_environment call_initial_memory call_trace
      call_final_temporary_environment call_final_memory call_outcome <->
    identical_action_execution function_entry ge
      (generated_stackref_cleanup_call generic_identifier value_identifier
        stackref_struct)
      environment call_temporary_environment call_initial_memory call_trace
      call_final_temporary_environment call_final_memory call_outcome).
  {
    intros.
    eapply generated_stackref_cleanup_calls_observationally_equivalent;
      eassumption.
  }
  split; intro Hexecution;
    unfold identical_action_execution,
      generated_stackref_cleanup_source_call_body in Hexecution |- *;
    Coqlib.inv Hexecution.
  - eapply ClightBigstep.exec_Sseq_1; [eassumption |].
    apply (proj1 (Hcalls _ _ _ _ _ _)). eassumption.
  - exfalso.
    match goal with
    | Hprefix : ClightBigstep.exec_stmt _ _ _ _ _
        (Clight.Sassign _ _) _ _ _ ?prefix_outcome,
      Habnormal : ?prefix_outcome <> ClightBigstep.Out_normal |- _ =>
      destruct (generated_stackref_cleanup_parameter_copy_is_normal
        _ _ _ _ _ _ _ _ _ _ _ Hprefix) as (_ & _ & Hnormal);
      exact (Habnormal Hnormal)
    end.
  - eapply ClightBigstep.exec_Sseq_1; [eassumption |].
    apply (proj2 (Hcalls _ _ _ _ _ _)). eassumption.
  - exfalso.
    match goal with
    | Hprefix : ClightBigstep.exec_stmt _ _ _ _ _
        (Clight.Sassign _ _) _ _ _ ?prefix_outcome,
      Habnormal : ?prefix_outcome <> ClightBigstep.Out_normal |- _ =>
      destruct (generated_stackref_cleanup_parameter_copy_is_normal
        _ _ _ _ _ _ _ _ _ _ _ Hprefix) as (_ & _ & Hnormal);
      exact (Habnormal Hnormal)
    end.
Qed.

(** The shared prefix is the compiler-emitted by-value parameter copy.  Once
    it has executed, one opaque helper execution witnesses the same complete
    trace, final memory, and statement outcome for both generated call sites.
    This is a relational call theorem, not a handwritten helper contract. *)
Theorem generated_stackref_cleanup_source_calls_coexecute :
  forall function_entry (ge : Clight.genv) environment
    initial_temporary_environment intermediate_temporary_environment
    initial_memory intermediate_memory final_memory fast_identifier
    generic_identifier (fast_block generic_block : Values.block)
    helper_function value_identifier stackref_struct argument_values trace
    result_value,
    environment ! fast_identifier = None ->
    environment ! generic_identifier = None ->
    Genv.find_symbol ge fast_identifier = Some fast_block ->
    Genv.find_symbol ge generic_identifier = Some generic_block ->
    Genv.find_def ge fast_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    Genv.find_def ge generic_block =
      Some (AST.Gfun (Ctypes.Internal helper_function)) ->
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (Clight.Sassign
        (Clight.Evar value_identifier
          (generated_stackref_cleanup_value_type stackref_struct))
        (Clight.Etempvar value_identifier
          (generated_stackref_cleanup_value_type stackref_struct)))
      Events.E0 intermediate_temporary_environment intermediate_memory
      ClightBigstep.Out_normal ->
    Clight.eval_exprlist ge environment intermediate_temporary_environment
      intermediate_memory
      ((Clight.Evar value_identifier
        (generated_stackref_cleanup_value_type stackref_struct)) :: nil)
      ((generated_stackref_cleanup_value_type stackref_struct) :: nil)
      argument_values ->
    Clight.type_of_fundef (Ctypes.Internal helper_function) =
      generated_stackref_cleanup_function_type stackref_struct ->
    ClightBigstep.eval_funcall function_entry ge intermediate_memory
      (Ctypes.Internal helper_function) argument_values trace final_memory
      result_value ->
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (generated_stackref_cleanup_source_call_body fast_identifier
        value_identifier stackref_struct)
      trace intermediate_temporary_environment final_memory
      ClightBigstep.Out_normal /\
    ClightBigstep.exec_stmt function_entry ge environment
      initial_temporary_environment initial_memory
      (generated_stackref_cleanup_source_call_body generic_identifier
        value_identifier stackref_struct)
      trace intermediate_temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment initial_temporary_environment
    intermediate_temporary_environment initial_memory intermediate_memory
    final_memory fast_identifier generic_identifier fast_block generic_block
    helper_function value_identifier stackref_struct argument_values trace
    result_value Hfast_local Hgeneric_local Hfast_symbol Hgeneric_symbol
    Hfast_definition Hgeneric_definition Hprefix Harguments Htype Hcall.
  split; unfold generated_stackref_cleanup_source_call_body.
  - eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := trace).
    + exact Hprefix.
    + eapply generated_stackref_cleanup_call_executes;
        eassumption.
  - eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := trace).
    + exact Hprefix.
    + eapply generated_stackref_cleanup_call_executes;
        eassumption.
Qed.

Print Assumptions checked_identical_action_pair_observation_agreement.
Print Assumptions direct_float_binary_postlude_stack_shape.
Print Assumptions retained_binary_postlude_stack_shape.
Print Assumptions consuming_binary_postlude_stack_shape.
Print Assumptions consuming_membership_postlude_stack_shape.
Print Assumptions generated_consuming_membership_postlude_stack_shape.
Print Assumptions generated_unary_postlude_agreement.
Print Assumptions generated_unary_postlude_stack_shape.
Print Assumptions identical_action_observation_bind_congruence.
Print Assumptions action_postlude_cleanup_observation_bind_congruence.
Print Assumptions statement_sequence_right_execution_agreement.
Print Assumptions statement_if_then_execution_agreement.
Print Assumptions statement_execution_agreement_transitive.
Print Assumptions constant_true_branch_execution_agreement.
Print Assumptions constant_false_branch_execution_agreement.
Print Assumptions natural_measure_truth_agreement.
Print Assumptions natural_measure_postlude_agreement.
Print Assumptions action_postlude_observation_bind_congruence.
Print Assumptions natural_measure_observation_bind_congruence.
Print Assumptions singleton_measure_postlude_agreement.
Print Assumptions singleton_measure_observation_bind_congruence.
Print Assumptions resource_abstracted_float_boxing_postlude_outcomes.
Print Assumptions
  generated_resource_abstracted_float_boxing_postlude_outcomes.
Print Assumptions generated_unary_stack_commit_normalization_agreement.
Print Assumptions generated_unary_stack_commit_body_executes.
Print Assumptions generated_unary_stack_memory_pointer_round_trip.
Print Assumptions generated_unary_stack_memory_top_lvalue.
Print Assumptions generated_unary_stack_memory_top_expression_value.
Print Assumptions generated_unary_stack_memory_pop_expression_value.
Print Assumptions generated_unary_stack_memory_push_expression_value.
Print Assumptions generated_unary_stack_memory_zero_index_lvalue.
Print Assumptions generated_unary_stack_memory_load_after_store.
Print Assumptions generated_unary_stack_memory_return_suffix_executes.
Print Assumptions generated_unary_stack_memory_overwrite_current_executes.
Print Assumptions generated_unary_stack_memory_overwrite_zero_executes.
Print Assumptions
  generated_unary_stack_memory_conditional_balance_executes.
Print Assumptions generated_unary_stack_memory_body_executes.
Print Assumptions
  generated_unary_cleanup_frame_root_extension_normalization.
Print Assumptions
  generated_unary_cleanup_frame_popped_prefix_normalization.
Print Assumptions
  generated_unary_cleanup_frame_publication_body_executes.
Print Assumptions
  generated_unary_cleanup_frame_observation_return_executes.
Print Assumptions generated_cleanup_private_callback_noninterference.
Print Assumptions generated_cleanup_frame_observing_callback_counterexample.
Print Assumptions generated_cleanup_callback_conditional_agreement.
Print Assumptions generated_cleanup_callback_frame_kind_agreement.
Print Assumptions generated_stackref_cleanup_call_executes.
Print Assumptions
  generated_stackref_cleanup_calls_observationally_equivalent.
Print Assumptions
  generated_stackref_cleanup_source_call_bodies_observationally_equivalent.
Print Assumptions generated_stackref_cleanup_source_calls_coexecute.
Print Assumptions guarded_recursion_entry_normalization.
