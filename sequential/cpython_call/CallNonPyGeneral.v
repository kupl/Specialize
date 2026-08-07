From Stdlib Require Import List Bool.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.

(** Hybrid logical model for CPython 3.15.0b4's
    [CALL_NON_PY_GENERAL].  The source-extracted fast action calls raw
    vectorcall, while generic [CALL] uses the instrumentation-aware wrapper.
    Their agreement when monitoring is inactive is an explicit trusted
    contract.  The model separately preserves vectorcall exceptions and the
    later [_CHECK_PERIODIC_AT_END] exception. *)
Module CPythonCallNonPyGeneral.
  Import CPythonCallPyExactArgs.

  Record NonPyState : Type := {
    machine_state : State;
    generic_vectorcall_completion : call_completion;
    raw_vectorcall_completion : call_completion;
    periodic_exception : option exception;
  }.

  Definition is_not_python_callable (callable : value) : bool :=
    match callable with
    | VExactFunction _ | VExactBoundMethod _ _ => false
    | _ => true
    end.

  Definition guard_call_non_py_general (input : NonPyState) : bool :=
    match decode_call (machine_state input) with
    | Some view => is_not_python_callable (view_callable view)
    | None => false
    end.

  Definition non_py_fast_path_precondition (input : NonPyState) : Prop :=
    exists view,
      decode_call (machine_state input) = Some view /\
      is_not_python_callable (view_callable view) = true.

  Definition complete_external_call
      (s : State) (view : call_view) (completion : call_completion) : Outcome :=
    let observed_events := events s ++
      [EExternalCall
         (view_callable view) (view_self view) (view_args view)] in
    match completion with
    | CallReturned result =>
        Normal
          {| stack := VResult result :: view_rest view;
             ip := S (ip s);
             exc := None;
             events := observed_events;
             oparg := oparg s;
             cached_function_version := cached_function_version s;
             pep523_hooked := pep523_hooked s;
             frame_stack_space := frame_stack_space s;
             recursion_remaining := recursion_remaining s |}
    | CallRaised error =>
        Raised
          {| stack := view_rest view;
             ip := ip s;
             exc := Some error;
             events := observed_events;
             oparg := oparg s;
             cached_function_version := cached_function_version s;
             pep523_hooked := pep523_hooked s;
             frame_stack_space := frame_stack_space s;
             recursion_remaining := recursion_remaining s |}
    end.

  Definition raise_periodic (s : State) (error : exception) : State :=
    {| stack := stack s;
       ip := ip s;
       exc := Some error;
       events := events s;
       oparg := oparg s;
       cached_function_version := cached_function_version s;
       pep523_hooked := pep523_hooked s;
       frame_stack_space := frame_stack_space s;
       recursion_remaining := recursion_remaining s |}.

  (** [_CHECK_PERIODIC_AT_END] runs only after a successful vectorcall. *)
  Definition apply_periodic
      (pending : option exception) (outcome : Outcome) : Outcome :=
    match outcome with
    | Normal completed =>
        match pending with
        | Some error => Raised (raise_periodic completed error)
        | None => Normal completed
        end
    | Raised failed => Raised failed
    | Deoptimized state => Deoptimized state
    end.

  Definition generic_non_py_call (input : NonPyState) : Outcome :=
    let s := machine_state input in
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction _ | VExactBoundMethod _ _ => generic_call s
        | _ =>
            apply_periodic (periodic_exception input)
              (complete_external_call s view
                (generic_vectorcall_completion input))
        end
    | None => generic_call s
    end.

  Definition external_vectorcall_contract (input : NonPyState) : Prop :=
    raw_vectorcall_completion input =
      generic_vectorcall_completion input.

  Definition specialized_call_non_py_general
      (input : NonPyState) : Outcome :=
    if guard_call_non_py_general input then
      match decode_call (machine_state input) with
      | Some view =>
          apply_periodic (periodic_exception input)
            (complete_external_call (machine_state input) view
              (raw_vectorcall_completion input))
      | None =>
          raise_without_pop (machine_state input) EInternalInvariant
      end
    else Deoptimized (machine_state input).

  Definition deopt_non_py (input : NonPyState) : NonPyState := input.

  Theorem call_non_py_general_guard_sufficient :
    forall input,
      guard_call_non_py_general input = true ->
      non_py_fast_path_precondition input.
  Proof.
    intros input Hguard.
    unfold guard_call_non_py_general in Hguard.
    destruct (decode_call (machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    exists view. split; assumption.
  Qed.

  Theorem call_non_py_general_refinement :
    forall input,
      external_vectorcall_contract input ->
      guard_call_non_py_general input = true ->
      contextual_refinement
        (specialized_call_non_py_general input)
        (generic_non_py_call input).
  Proof.
    intros input Hcontract Hguard.
    destruct (call_non_py_general_guard_sufficient input Hguard)
      as [view [Hdecode Hnonpy]].
    unfold contextual_refinement, specialized_call_non_py_general,
      generic_non_py_call.
    rewrite Hguard, Hdecode.
    destruct (view_callable view); simpl in Hnonpy; try discriminate;
      simpl; rewrite Hcontract; reflexivity.
  Qed.

  Theorem call_non_py_general_deopt_preservation :
    forall input,
      guard_call_non_py_general input = false ->
      contextual_refinement
        (generic_non_py_call (deopt_non_py input))
        (generic_non_py_call input).
  Proof. reflexivity. Qed.

  Definition dispatch_call_non_py_general (input : NonPyState) : Outcome :=
    if guard_call_non_py_general input
    then specialized_call_non_py_general input
    else generic_non_py_call (deopt_non_py input).

  Theorem dispatch_call_non_py_general_matches_generic :
    forall input,
      external_vectorcall_contract input ->
      dispatch_call_non_py_general input = generic_non_py_call input.
  Proof.
    intros input Hcontract.
    unfold dispatch_call_non_py_general.
    destruct (guard_call_non_py_general input) eqn:Hguard.
    - exact (call_non_py_general_refinement input Hcontract Hguard).
    - reflexivity.
  Qed.

  Record CertifiedNonPyInput : Type := {
    certified_non_py_state : NonPyState;
    certified_vectorcall_contract :
      external_vectorcall_contract certified_non_py_state;
  }.

  Definition unsound_external_state : State :=
    {| stack := [VArgument 5; VNull; VOther 99];
       ip := 2;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition instrumentation_counterexample : NonPyState :=
    {| machine_state := unsound_external_state;
       generic_vectorcall_completion := CallReturned 10;
       raw_vectorcall_completion := CallReturned 20;
       periodic_exception := None |}.

  Theorem runtime_guards_do_not_prove_vectorcall_equivalence :
    guard_call_non_py_general instrumentation_counterexample = true /\
    ~ contextual_refinement
        (specialized_call_non_py_general instrumentation_counterexample)
        (generic_non_py_call instrumentation_counterexample).
  Proof. split; [reflexivity|intros H; discriminate H]. Qed.
End CPythonCallNonPyGeneral.

Print Assumptions
  CPythonCallNonPyGeneral.call_non_py_general_guard_sufficient.
Print Assumptions CPythonCallNonPyGeneral.call_non_py_general_refinement.
Print Assumptions
  CPythonCallNonPyGeneral.call_non_py_general_deopt_preservation.
Print Assumptions
  CPythonCallNonPyGeneral.dispatch_call_non_py_general_matches_generic.
Print Assumptions
  CPythonCallNonPyGeneral.runtime_guards_do_not_prove_vectorcall_equivalence.
