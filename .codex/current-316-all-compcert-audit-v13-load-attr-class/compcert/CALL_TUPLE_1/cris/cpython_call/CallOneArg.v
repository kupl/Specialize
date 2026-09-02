From Stdlib Require Import List Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Shared Outcome semantics for CPython 3.15.0b4's [CALL_TYPE_1],
    [CALL_STR_1], and [CALL_TUPLE_1].  Their runtime macros guard the NULL
    sentinel and exact builtin-class identity, while [oparg = 1] is known
    only from [specialize_class_call]'s installation path. *)
Module CPythonCallOneArg.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive OneArgKind : Type :=
  | CallTypeOne
  | CallStrOne
  | CallTupleOne.

  Definition expected_callable_tag (kind : OneArgKind) : nat :=
    match kind with
    | CallTypeOne => 1
    | CallStrOne => 2
    | CallTupleOne => 3
    end.

  Definition has_periodic_check (kind : OneArgKind) : bool :=
    match kind with
    | CallTypeOne => false
    | CallStrOne | CallTupleOne => true
    end.

  Record OneArgState : Type := {
    one_arg_non_py_state : NonPyState;
    one_arg_direct_completion : call_completion;
  }.

  Definition one_arg_machine_state (input : OneArgState) : State :=
    machine_state (one_arg_non_py_state input).

  Definition guard_one_arg
      (kind : OneArgKind) (input : OneArgState) : bool :=
    match decode_call (one_arg_machine_state input) with
    | Some view =>
        match view_self view, view_callable view with
        | VNull, VOther tag => Nat.eqb tag (expected_callable_tag kind)
        | _, _ => false
        end
    | None => false
    end.

  Definition one_arg_fast_path_precondition
      (kind : OneArgKind) (input : OneArgState) : Prop :=
    exists view tag,
      decode_call (one_arg_machine_state input) = Some view /\
      view_self view = VNull /\
      view_callable view = VOther tag /\
      Nat.eqb tag (expected_callable_tag kind) = true /\
      oparg (one_arg_machine_state input) = 1.

  Definition generic_one_arg_call (input : OneArgState) : Outcome :=
    generic_non_py_call (one_arg_non_py_state input).

  (** Generic [CALL] restricted to the exact immutable builtin class selected
      by the installer and runtime guards.  Source/Clight evidence establishes
      that the selected vectorcall branch reaches the same opaque completion;
      this model therefore shares that completion without assigning the
      projection or unary provider a Python denotation. *)
  Definition selected_one_arg_non_py_state
      (input : OneArgState) : NonPyState :=
    {| machine_state := machine_state (one_arg_non_py_state input);
       generic_vectorcall_completion := one_arg_direct_completion input;
       raw_vectorcall_completion :=
         raw_vectorcall_completion (one_arg_non_py_state input);
       periodic_exception := periodic_exception (one_arg_non_py_state input) |}.

  Definition generic_selected_one_arg_call
      (input : OneArgState) : Outcome :=
    generic_non_py_call (selected_one_arg_non_py_state input).

  Definition one_arg_result_validation_admissible
      (input : OneArgState) : Prop :=
    match one_arg_direct_completion input with
    | CallReturned _ => exc (one_arg_machine_state input) = None
    | CallRaised _ => True
    end.

  Definition one_arg_observable_boundary
      (kind : OneArgKind) (input : OneArgState) : Prop :=
    one_arg_result_validation_admissible input /\
    (if has_periodic_check kind then True
     else periodic_exception (one_arg_non_py_state input) = None).

  (** Imaginary specification for [Py_TYPE], [PyObject_Str], or
      [PySequence_Tuple] versus generic vectorcall.  [CALL_TYPE_1] omits the
      periodic check, so equality additionally relies on the initial proof
      profile's exclusion of pending signal/periodic exceptions. *)
  Definition one_arg_direct_contract
      (kind : OneArgKind) (input : OneArgState) : Prop :=
    one_arg_direct_completion input =
      generic_vectorcall_completion (one_arg_non_py_state input) /\
    (if has_periodic_check kind then True
     else periodic_exception (one_arg_non_py_state input) = None).

  Definition complete_one_arg_direct
      (kind : OneArgKind) (input : OneArgState) (view : call_view) : Outcome :=
    let direct :=
      complete_external_call (one_arg_machine_state input) view
        (one_arg_direct_completion input) in
    if has_periodic_check kind
    then apply_periodic
      (periodic_exception (one_arg_non_py_state input)) direct
    else direct.

  Definition specialized_one_arg
      (kind : OneArgKind) (input : OneArgState) : Outcome :=
    if guard_one_arg kind input then
      match decode_call (one_arg_machine_state input) with
      | Some view => complete_one_arg_direct kind input view
      | None => raise_without_pop
          (one_arg_machine_state input) EInternalInvariant
      end
    else Deoptimized (one_arg_machine_state input).

  Definition deopt_one_arg (input : OneArgState) : OneArgState := input.

  Theorem one_arg_guard_sufficient :
    forall kind input,
      oparg (one_arg_machine_state input) = 1 ->
      guard_one_arg kind input = true ->
      one_arg_fast_path_precondition kind input.
  Proof.
    intros kind input Harity Hguard.
    unfold guard_one_arg in Hguard.
    destruct (decode_call (one_arg_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_self view) as
      [function|function receiver|argument| |result|self_tag]
      eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    exists view, tag. repeat split; assumption.
  Qed.

  Theorem one_arg_refinement :
    forall kind input,
      one_arg_direct_contract kind input ->
      guard_one_arg kind input = true ->
      contextual_refinement
        (specialized_one_arg kind input)
        (generic_one_arg_call input).
  Proof.
    intros kind input [Hcompletion Hperiodic] Hguard.
    unfold contextual_refinement, specialized_one_arg.
    rewrite Hguard.
    unfold guard_one_arg in Hguard.
    destruct (decode_call (one_arg_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_self view) as
      [function|function receiver|argument| |result|self_tag]
      eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    unfold generic_one_arg_call, generic_non_py_call.
    unfold one_arg_machine_state in Hdecode |- *.
    rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    unfold complete_one_arg_direct.
    destruct kind; simpl in Hperiodic |- *.
    - rewrite Hcompletion, Hperiodic.
      unfold one_arg_machine_state.
      destruct
        (generic_vectorcall_completion (one_arg_non_py_state input));
        reflexivity.
    - rewrite Hcompletion. reflexivity.
    - rewrite Hcompletion. reflexivity.
  Qed.

  Theorem one_arg_selected_refinement :
    forall kind input,
      one_arg_observable_boundary kind input ->
      guard_one_arg kind input = true ->
      contextual_refinement
        (specialized_one_arg kind input)
        (generic_selected_one_arg_call input).
  Proof.
    intros kind input [Hresult Hboundary] Hguard.
    unfold contextual_refinement, specialized_one_arg.
    rewrite Hguard.
    unfold guard_one_arg in Hguard.
    destruct (decode_call (one_arg_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_self view) as
      [function|function receiver|argument| |result|self_tag]
      eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    unfold generic_selected_one_arg_call, generic_non_py_call,
      selected_one_arg_non_py_state.
    unfold one_arg_machine_state in Hdecode |- *.
    cbn. rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    unfold complete_one_arg_direct.
    destruct kind; simpl in Hboundary |- *.
    - rewrite Hboundary.
      destruct (one_arg_direct_completion input); reflexivity.
    - reflexivity.
    - reflexivity.
  Qed.

  (** Keep the source/Clight receipts in the type of the checked fast-stage
      result.  Earlier versions accepted the two propositions as premises and
      then returned only [contextual_refinement]; because the opaque quotient
      is parametric, those premises were not present in the returned proof
      object.  This record makes omission of either checked source relation a
      kernel-visible type error while still assigning no Python denotation to
      the common provider. *)
  Record OneArgSourceCheckedRefinement
      (selected_action_source_agreement : Prop)
      (result_validation_source_agreement : Prop)
      (kind : OneArgKind) (input : OneArgState) : Prop := {
    one_arg_checked_action_source :
      selected_action_source_agreement;
    one_arg_checked_result_validation_source :
      result_validation_source_agreement;
    one_arg_checked_outcome_refinement :
      contextual_refinement
        (specialized_one_arg kind input)
        (generic_selected_one_arg_call input);
  }.

  Theorem one_arg_refinement_with_clight_receipt :
    forall (selected_action_source_agreement : Prop)
      (result_validation_source_agreement : Prop),
      selected_action_source_agreement ->
      result_validation_source_agreement ->
      forall kind input,
        one_arg_observable_boundary kind input ->
        guard_one_arg kind input = true ->
        OneArgSourceCheckedRefinement
          selected_action_source_agreement
          result_validation_source_agreement kind input.
  Proof.
    intros selected_action_source_agreement
      result_validation_source_agreement Haction Hresult kind input
      Hboundary Hguard.
    constructor.
    - exact Haction.
    - exact Hresult.
    - exact (one_arg_selected_refinement
        kind input Hboundary Hguard).
  Qed.

  Theorem one_arg_deopt_preservation :
    forall kind input,
      guard_one_arg kind input = false ->
      contextual_refinement
        (generic_one_arg_call (deopt_one_arg input))
        (generic_one_arg_call input).
  Proof. reflexivity. Qed.

  Definition dispatch_one_arg
      (kind : OneArgKind) (input : OneArgState) : Outcome :=
    if guard_one_arg kind input
    then specialized_one_arg kind input
    else generic_one_arg_call (deopt_one_arg input).

  Definition dispatch_selected_one_arg
      (kind : OneArgKind) (input : OneArgState) : Outcome :=
    if guard_one_arg kind input
    then specialized_one_arg kind input
    else generic_selected_one_arg_call (deopt_one_arg input).

  Theorem dispatch_selected_one_arg_matches_generic :
    forall kind input,
      one_arg_observable_boundary kind input ->
      dispatch_selected_one_arg kind input =
        generic_selected_one_arg_call input.
  Proof.
    intros kind input Hboundary.
    unfold dispatch_selected_one_arg.
    destruct (guard_one_arg kind input) eqn:Hguard.
    - exact (one_arg_selected_refinement kind input Hboundary Hguard).
    - reflexivity.
  Qed.

  Theorem dispatch_one_arg_matches_generic :
    forall kind input,
      one_arg_direct_contract kind input ->
      dispatch_one_arg kind input = generic_one_arg_call input.
  Proof.
    intros kind input Hcontract.
    unfold dispatch_one_arg.
    destruct (guard_one_arg kind input) eqn:Hguard.
    - exact (one_arg_refinement kind input Hcontract Hguard).
    - reflexivity.
  Qed.

  (** The runtime guards themselves accept an instruction whose operand is
      zero.  Such a state cannot be installed by CPython's checked
      [specialize_class_call] path; this witness makes that source-derived
      installation invariant indispensable rather than silently assumed. *)
  Definition missing_installation_state : OneArgState :=
    {| one_arg_non_py_state :=
         {| machine_state :=
              {| stack := [VNull; VOther 1];
                 ip := 0;
                 exc := None;
                 events := [];
                 oparg := 0;
                 cached_function_version := 0;
                 pep523_hooked := false;
                 frame_stack_space := true;
                 recursion_remaining := 2 |};
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       one_arg_direct_completion := CallReturned 10 |}.

  Theorem runtime_guards_do_not_imply_installed_arity :
    guard_one_arg CallTypeOne missing_installation_state = true /\
    ~ one_arg_fast_path_precondition
        CallTypeOne missing_installation_state.
  Proof.
    split; [reflexivity|].
    intros (view & tag & Hdecode & Hself & Hcallable & Htag & Harity).
    discriminate Harity.
  Qed.
End CPythonCallOneArg.

Print Assumptions CPythonCallOneArg.one_arg_guard_sufficient.
Print Assumptions CPythonCallOneArg.one_arg_refinement.
Print Assumptions CPythonCallOneArg.one_arg_selected_refinement.
Print Assumptions
  CPythonCallOneArg.one_arg_refinement_with_clight_receipt.
Print Assumptions CPythonCallOneArg.one_arg_deopt_preservation.
Print Assumptions CPythonCallOneArg.dispatch_one_arg_matches_generic.
Print Assumptions
  CPythonCallOneArg.dispatch_selected_one_arg_matches_generic.
Print Assumptions
  CPythonCallOneArg.runtime_guards_do_not_imply_installed_arity.
