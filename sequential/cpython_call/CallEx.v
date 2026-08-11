From Stdlib Require Import List Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.

(** Proof-oriented semantics for CPython 3.15.0b4's [CALL_FUNCTION_EX]
    specializations.

    The concrete stack is represented top first as
    [kwargs; callargs; NULL; callable; rest].  [ex_arguments] is the logical
    sequence denoted by [callargs].  This is an imaginary specification for
    [_MAKE_CALLARGS_A_TUPLE]: successful conversion preserves that sequence;
    a failed iterable check or tuple conversion raises the recorded exception
    without popping the four operands.  Allocation failure, reference counts,
    monitoring, free-threaded execution, signals, and Tier 2/JIT remain outside
    the current profile.

    Generic exact-Python execution reaches [start_frame], which invokes
    [_Py_EnterRecursivePy].  [CALL_EX_PY] instead ends in [_PUSH_FRAME], whose
    source expansion decrements the recursion budget without checking it.  The
    model therefore proves a positive-budget safe region and compiles the
    zero-budget contextual-refinement failure region. *)
Module CPythonCallEx.
  Import CPythonCallPyExactArgs.

  Inductive ex_event : Type :=
  | EExPythonCall
      (function : nat) (args : list value) (kwargs : option value)
  | EExExternalCall
      (callable : value) (args : list value) (kwargs : option value).

  Record ExState : Type := {
    ex_stack : list value;
    ex_ip : nat;
    ex_exc : option exception;
    ex_events : list ex_event;
    ex_arguments : list value;
    ex_callargs_exact_tuple : bool;
    ex_tuple_conversion_error : option exception;
    ex_kwargs_exact_dict : bool;
    ex_pep523_hooked : bool;
    ex_recursion_remaining : nat;
    ex_generic_external_completion : call_completion;
    ex_direct_external_completion : call_completion;
    ex_periodic_exception : option exception;
  }.

  Inductive ExOutcome : Type :=
  | ExNormal (state : ExState)
  | ExRaised (state : ExState)
  | ExDeoptimized (state : ExState).

  Record ex_call_view : Type := {
    ex_view_kwargs : value;
    ex_view_callargs : value;
    ex_view_callable : value;
    ex_view_rest : list value;
  }.

  Definition decode_ex_call (s : ExState) : option ex_call_view :=
    match ex_stack s with
    | kwargs :: callargs :: VNull :: callable :: rest =>
        Some
          {| ex_view_kwargs := kwargs;
             ex_view_callargs := callargs;
             ex_view_callable := callable;
             ex_view_rest := rest |}
    | _ => None
    end.

  Definition observed_kwargs (view : ex_call_view) : option value :=
    match ex_view_kwargs view with
    | VNull => None
    | kwargs => Some kwargs
    end.

  Definition kwargs_well_formed (s : ExState) (view : ex_call_view) : Prop :=
    ex_view_kwargs view = VNull \/ ex_kwargs_exact_dict s = true.

  Definition ex_source_precondition (s : ExState) : Prop :=
    exists view,
      decode_ex_call s = Some view /\ kwargs_well_formed s view.

  Definition with_ex_observation
      (s : ExState) (stack' : list value) (ip' : nat)
      (error : option exception) (events' : list ex_event) : ExState :=
    {| ex_stack := stack';
       ex_ip := ip';
       ex_exc := error;
       ex_events := events';
       ex_arguments := ex_arguments s;
       ex_callargs_exact_tuple := ex_callargs_exact_tuple s;
       ex_tuple_conversion_error := ex_tuple_conversion_error s;
       ex_kwargs_exact_dict := ex_kwargs_exact_dict s;
       ex_pep523_hooked := ex_pep523_hooked s;
       ex_recursion_remaining := ex_recursion_remaining s;
       ex_generic_external_completion := ex_generic_external_completion s;
       ex_direct_external_completion := ex_direct_external_completion s;
       ex_periodic_exception := ex_periodic_exception s |}.

  Definition raise_ex_without_pop
      (s : ExState) (error : exception) : ExOutcome :=
    ExRaised
      (with_ex_observation s (ex_stack s) (ex_ip s) (Some error)
        (ex_events s)).

  Definition callargs_conversion_error (s : ExState) : option exception :=
    if ex_callargs_exact_tuple s
    then None
    else ex_tuple_conversion_error s.

  Definition complete_ex_python
      (s : ExState) (view : ex_call_view) (function : py_function)
      (completion : call_completion) : ExOutcome :=
    let observed := ex_events s ++
      [EExPythonCall
        (function_id function) (ex_arguments s) (observed_kwargs view)] in
    match completion with
    | CallReturned result =>
        ExNormal
          (with_ex_observation s
            (VResult result :: ex_view_rest view) (S (ex_ip s)) None
            observed)
    | CallRaised error =>
        ExRaised
          (with_ex_observation s (ex_view_rest view) (ex_ip s)
            (Some error) observed)
    end.

  Definition complete_ex_external
      (s : ExState) (view : ex_call_view)
      (completion : call_completion) : ExOutcome :=
    let observed := ex_events s ++
      [EExExternalCall
        (ex_view_callable view) (ex_arguments s) (observed_kwargs view)] in
    match completion with
    | CallReturned result =>
        ExNormal
          (with_ex_observation s
            (VResult result :: ex_view_rest view) (S (ex_ip s)) None
            observed)
    | CallRaised error =>
        ExRaised
          (with_ex_observation s (ex_view_rest view) (ex_ip s)
            (Some error) observed)
    end.

  Definition raise_ex_recursion
      (s : ExState) (view : ex_call_view) (function : py_function)
      : ExOutcome :=
    ExRaised
      (with_ex_observation s (ex_view_rest view) (ex_ip s)
        (Some ERecursionError)
        (ex_events s ++
          [EExPythonCall
            (function_id function) (ex_arguments s)
            (observed_kwargs view)])) .

  Definition apply_ex_periodic
      (pending : option exception) (outcome : ExOutcome) : ExOutcome :=
    match outcome with
    | ExNormal completed =>
        match pending with
        | Some error =>
            ExRaised
              (with_ex_observation completed
                (ex_stack completed) (ex_ip completed) (Some error)
                (ex_events completed))
        | None => ExNormal completed
        end
    | ExRaised failed => ExRaised failed
    | ExDeoptimized state => ExDeoptimized state
    end.

  Definition is_default_exact_python_callable (callable : value) : bool :=
    match callable with
    | VExactFunction function => function_default_vectorcall function
    | _ => false
    end.

  Definition generic_ready_call
      (s : ExState) (view : ex_call_view) : ExOutcome :=
    match ex_view_callable view with
    | VExactFunction function =>
        if negb (ex_pep523_hooked s) &&
           function_default_vectorcall function
        then
          match ex_recursion_remaining s with
          | O => raise_ex_recursion s view function
          | S _ =>
              complete_ex_python s view function
                (function_generic_completion function)
          end
        else
          apply_ex_periodic (ex_periodic_exception s)
            (complete_ex_external s view
              (ex_generic_external_completion s))
    | _ =>
        apply_ex_periodic (ex_periodic_exception s)
          (complete_ex_external s view
            (ex_generic_external_completion s))
    end.

  (** Imaginary specification for generic [CALL_FUNCTION_EX]. *)
  Definition generic_call_ex (s : ExState) : ExOutcome :=
    match decode_ex_call s with
    | Some view =>
        match callargs_conversion_error s with
        | Some error => raise_ex_without_pop s error
        | None => generic_ready_call s view
        end
    | None => raise_ex_without_pop s EStackUnderflow
    end.

  Definition guard_call_ex_py (s : ExState) : bool :=
    match decode_ex_call s with
    | Some view =>
        negb (ex_pep523_hooked s) &&
        is_default_exact_python_callable (ex_view_callable view)
    | None => false
    end.

  Definition ex_py_fast_path_precondition (s : ExState) : Prop :=
    exists view function,
      decode_ex_call s = Some view /\
      ex_view_callable view = VExactFunction function /\
      ex_pep523_hooked s = false /\
      function_default_vectorcall function = true.

  Definition ex_frame_contract (s : ExState) : Prop :=
    forall view function,
      decode_ex_call s = Some view ->
      ex_view_callable view = VExactFunction function ->
      function_frame_completion function =
        function_generic_completion function.

  Definition specialized_call_ex_py (s : ExState) : ExOutcome :=
    if guard_call_ex_py s then
      match decode_ex_call s with
      | Some view =>
          match callargs_conversion_error s with
          | Some error => raise_ex_without_pop s error
          | None =>
              match ex_view_callable view with
              | VExactFunction function =>
                  complete_ex_python s view function
                    (function_frame_completion function)
              | _ => raise_ex_without_pop s EInternalInvariant
              end
          end
      | None => raise_ex_without_pop s EInternalInvariant
      end
    else ExDeoptimized s.

  Definition contextual_refinement
      (implementation specification : ExOutcome) : Prop :=
    implementation = specification.

  Theorem call_ex_py_guard_sufficient :
    forall s,
      guard_call_ex_py s = true ->
      ex_py_fast_path_precondition s.
  Proof.
    intros s Hguard. unfold guard_call_ex_py in Hguard.
    destruct (decode_ex_call s) as [view|] eqn:Hdecode; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hcallable].
    apply negb_true_iff in Hpep.
    unfold is_default_exact_python_callable in Hcallable.
    destruct (ex_view_callable view) as
      [function|method receiver|argument| |result|tag]
      eqn:Hfunction; try discriminate.
    exists view, function. repeat split; assumption.
  Qed.

  Theorem call_ex_py_refinement_in_safe_region :
    forall s,
      ex_frame_contract s ->
      guard_call_ex_py s = true ->
      Nat.ltb 0 (ex_recursion_remaining s) = true ->
      contextual_refinement
        (specialized_call_ex_py s) (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard Hrecursion.
    destruct (call_ex_py_guard_sufficient s Hguard)
      as (view & function & Hdecode & Hfunction & Hpep & Hdefault).
    pose proof (Hcontract view function Hdecode Hfunction) as Hcompletion.
    unfold contextual_refinement, specialized_call_ex_py, generic_call_ex.
    rewrite Hguard, Hdecode.
    destruct (callargs_conversion_error s) as [error|]; try reflexivity.
    rewrite Hfunction. unfold generic_ready_call. rewrite Hfunction.
    rewrite Hpep, Hdefault. simpl.
    destruct (ex_recursion_remaining s); simpl in Hrecursion;
      try discriminate.
    rewrite Hcompletion. reflexivity.
  Qed.

  (** Candidate source repair: add the same recursion-budget check used by
      ordinary Python frame entry before the unchecked [_PUSH_FRAME].  The
      source predicate deoptimizes at budgets 0 and 1, so it is deliberately
      stronger than the [> 0] premise needed by the semantic lemma above. *)
  Definition guard_call_ex_py_guarded (s : ExState) : bool :=
    guard_call_ex_py s && Nat.ltb 1 (ex_recursion_remaining s).

  Definition ex_py_guarded_fast_path_precondition (s : ExState) : Prop :=
    ex_py_fast_path_precondition s /\
    Nat.ltb 1 (ex_recursion_remaining s) = true.

  Theorem call_ex_py_guarded_guard_sufficient :
    forall s,
      guard_call_ex_py_guarded s = true ->
      ex_py_guarded_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_ex_py_guarded in Hguard.
    apply andb_true_iff in Hguard as [Hcall Hrecursion].
    split.
    - apply call_ex_py_guard_sufficient. exact Hcall.
    - exact Hrecursion.
  Qed.

  Theorem call_ex_py_guarded_refinement :
    forall s,
      ex_frame_contract s ->
      guard_call_ex_py_guarded s = true ->
      contextual_refinement
        (specialized_call_ex_py s) (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard.
    unfold guard_call_ex_py_guarded in Hguard.
    apply andb_true_iff in Hguard as [Hcall Hrecursion].
    apply call_ex_py_refinement_in_safe_region; try assumption.
    apply Nat.ltb_lt. apply Nat.ltb_lt in Hrecursion. lia.
  Qed.

  Theorem call_ex_py_guarded_deopt_preservation :
    forall s,
      guard_call_ex_py_guarded s = false ->
      contextual_refinement
        (generic_call_ex s) (generic_call_ex s).
  Proof. reflexivity. Qed.

  (** Each source guard of the repaired [CALL_EX_PY] macro is represented
      independently.  This model is used by the mutation audit: removing one
      component keeps every other source guard in place and executes the same
      unchecked Python-frame body as the specialization. *)
  Inductive ExPyGuardComponent : Type :=
  | ExPyPep523
  | ExPyCallableShape
  | ExPyDefaultVectorcall
  | ExPyRecursion.

  Definition ex_py_component_eqb
      (left right : ExPyGuardComponent) : bool :=
    match left, right with
    | ExPyPep523, ExPyPep523
    | ExPyCallableShape, ExPyCallableShape
    | ExPyDefaultVectorcall, ExPyDefaultVectorcall
    | ExPyRecursion, ExPyRecursion => true
    | _, _ => false
    end.

  Definition ex_py_retained
      (removed candidate : ExPyGuardComponent) : bool :=
    negb (ex_py_component_eqb removed candidate).

  Definition unchecked_ex_default_vectorcall (callable : value) : bool :=
    match callable with
    | VExactFunction function => function_default_vectorcall function
    | _ => true
    end.

  Definition guard_call_ex_py_guarded_without
      (removed : ExPyGuardComponent) (s : ExState) : bool :=
    match decode_ex_call s with
    | Some view =>
        let callable := ex_view_callable view in
        (if ex_py_retained removed ExPyPep523
         then negb (ex_pep523_hooked s) else true) &&
        (if ex_py_retained removed ExPyCallableShape
         then match callable with VExactFunction _ => true | _ => false end
         else true) &&
        (if ex_py_retained removed ExPyDefaultVectorcall
         then unchecked_ex_default_vectorcall callable else true) &&
        (if ex_py_retained removed ExPyRecursion
         then Nat.ltb 1 (ex_recursion_remaining s) else true)
    | None => false
    end.

  Definition specialized_call_ex_py_guarded_without
      (removed : ExPyGuardComponent) (s : ExState) : ExOutcome :=
    if guard_call_ex_py_guarded_without removed s then
      match decode_ex_call s with
      | Some view =>
          match callargs_conversion_error s with
          | Some error => raise_ex_without_pop s error
          | None =>
              match ex_view_callable view with
              | VExactFunction function =>
                  complete_ex_python s view function
                    (function_frame_completion function)
              | _ => raise_ex_without_pop s EInternalInvariant
              end
          end
      | None => raise_ex_without_pop s EInternalInvariant
      end
    else ExDeoptimized s.

  Definition ex_guard_function (default_vectorcall : bool) : py_function :=
    {| function_id := 73;
       function_exact := true;
       function_version := 1;
       function_arity := 0;
       function_generic_completion := CallReturned 10;
       function_frame_completion := CallReturned 10;
       function_default_vectorcall := default_vectorcall |}.

  Definition ex_py_guard_witness
      (removed : ExPyGuardComponent) : ExState :=
    let callable :=
      match removed with
      | ExPyCallableShape => VOther 99
      | ExPyDefaultVectorcall => VExactFunction (ex_guard_function false)
      | _ => VExactFunction (ex_guard_function true)
      end in
    {| ex_stack := [VNull; VArgument 1; VNull; callable];
       ex_ip := 5;
       ex_exc := None;
       ex_events := [];
       ex_arguments := [];
       ex_callargs_exact_tuple := true;
       ex_tuple_conversion_error := None;
       ex_kwargs_exact_dict := true;
       ex_pep523_hooked :=
         match removed with ExPyPep523 => true | _ => false end;
       ex_recursion_remaining :=
         match removed with ExPyRecursion => 0 | _ => 2 end;
       ex_generic_external_completion := CallReturned 10;
       ex_direct_external_completion := CallReturned 10;
       ex_periodic_exception := None |}.

  Theorem call_ex_py_guard_necessary :
    forall removed,
      guard_call_ex_py_guarded_without removed
        (ex_py_guard_witness removed) = true /\
      guard_call_ex_py_guarded (ex_py_guard_witness removed) = false /\
      ~ contextual_refinement
          (specialized_call_ex_py_guarded_without removed
            (ex_py_guard_witness removed))
          (generic_call_ex (ex_py_guard_witness removed)).
  Proof.
    intros removed. destruct removed;
      repeat split; try reflexivity; intros H; discriminate H.
  Qed.

  Definition guard_call_ex_non_py (s : ExState) : bool :=
    match decode_ex_call s with
    | Some view =>
        negb (is_default_exact_python_callable (ex_view_callable view))
    | None => false
    end.

  Definition ex_non_py_fast_path_precondition (s : ExState) : Prop :=
    exists view,
      decode_ex_call s = Some view /\
      is_default_exact_python_callable (ex_view_callable view) = false.

  Definition ex_external_call_contract (s : ExState) : Prop :=
    ex_direct_external_completion s = ex_generic_external_completion s.

  (** [PyObject_Call] used by the non-Python specialization still follows an
      exact default Python function's vectorcall slot.  We expose that route
      rather than treating every call as an opaque external completion. *)
  Definition direct_ex_call
      (s : ExState) (view : ex_call_view) : ExOutcome :=
    match ex_view_callable view with
    | VExactFunction function =>
        if negb (ex_pep523_hooked s) &&
           function_default_vectorcall function
        then
          match ex_recursion_remaining s with
          | O => raise_ex_recursion s view function
          | S _ =>
              complete_ex_python s view function
                (function_generic_completion function)
          end
        else
          apply_ex_periodic (ex_periodic_exception s)
            (complete_ex_external s view
              (ex_direct_external_completion s))
    | _ =>
        apply_ex_periodic (ex_periodic_exception s)
          (complete_ex_external s view
            (ex_direct_external_completion s))
    end.

  Definition specialized_call_ex_non_py (s : ExState) : ExOutcome :=
    if guard_call_ex_non_py s then
      match decode_ex_call s with
      | Some view =>
          match callargs_conversion_error s with
          | Some error => raise_ex_without_pop s error
          | None => direct_ex_call s view
          end
      | None => raise_ex_without_pop s EInternalInvariant
      end
    else ExDeoptimized s.

  Theorem call_ex_non_py_guard_sufficient :
    forall s,
      guard_call_ex_non_py s = true ->
      ex_non_py_fast_path_precondition s.
  Proof.
    intros s Hguard. unfold guard_call_ex_non_py in Hguard.
    destruct (decode_ex_call s) as [view|] eqn:Hdecode; try discriminate.
    apply negb_true_iff in Hguard.
    exists view. split; assumption.
  Qed.

  Definition guard_call_ex_non_py_without_python_exclusion
      (s : ExState) : bool :=
    match decode_ex_call s with Some _ => true | None => false end.

  Definition specialized_call_ex_non_py_without_python_exclusion
      (s : ExState) : ExOutcome :=
    if guard_call_ex_non_py_without_python_exclusion s then
      match decode_ex_call s with
      | Some view =>
          match callargs_conversion_error s with
          | Some error => raise_ex_without_pop s error
          | None => direct_ex_call s view
          end
      | None => raise_ex_without_pop s EInternalInvariant
      end
    else ExDeoptimized s.

  Theorem call_ex_non_py_without_python_exclusion_refinement :
    forall s,
      ex_external_call_contract s ->
      guard_call_ex_non_py_without_python_exclusion s = true ->
      contextual_refinement
        (specialized_call_ex_non_py_without_python_exclusion s)
        (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard.
    unfold guard_call_ex_non_py_without_python_exclusion in Hguard.
    destruct (decode_ex_call s) as [view|] eqn:Hdecode; try discriminate.
    unfold contextual_refinement,
      specialized_call_ex_non_py_without_python_exclusion, generic_call_ex.
    unfold guard_call_ex_non_py_without_python_exclusion. rewrite Hdecode.
    destruct (callargs_conversion_error s) as [error|]; try reflexivity.
    unfold direct_ex_call, generic_ready_call.
    destruct (ex_view_callable view) as
      [function|method receiver|argument| |result|tag];
      try rewrite Hcontract; reflexivity.
  Qed.

  Theorem call_ex_non_py_refinement :
    forall s,
      ex_external_call_contract s ->
      guard_call_ex_non_py s = true ->
      contextual_refinement
        (specialized_call_ex_non_py s) (generic_call_ex s).
  Proof.
    intros s Hcontract Hguard.
    destruct (call_ex_non_py_guard_sufficient s Hguard)
      as [view [Hdecode Hnonpy]].
    unfold contextual_refinement, specialized_call_ex_non_py,
      generic_call_ex.
    rewrite Hguard, Hdecode.
    destruct (callargs_conversion_error s) as [error|]; try reflexivity.
    unfold direct_ex_call, generic_ready_call.
    destruct (ex_view_callable view) as
      [function|method receiver|argument| |result|tag]
      eqn:Hcallable; simpl in Hnonpy.
    - rewrite Hnonpy, andb_false_r, Hcontract. reflexivity.
    - rewrite Hcontract. reflexivity.
    - rewrite Hcontract. reflexivity.
    - rewrite Hcontract. reflexivity.
    - rewrite Hcontract. reflexivity.
    - rewrite Hcontract. reflexivity.
  Qed.

  Definition deopt_ex (s : ExState) : ExState := s.

  Theorem call_ex_py_deopt_preservation :
    forall s,
      guard_call_ex_py s = false ->
      contextual_refinement
        (generic_call_ex (deopt_ex s)) (generic_call_ex s).
  Proof. reflexivity. Qed.

  Theorem call_ex_non_py_deopt_preservation :
    forall s,
      guard_call_ex_non_py s = false ->
      contextual_refinement
        (generic_call_ex (deopt_ex s)) (generic_call_ex s).
  Proof. reflexivity. Qed.

  (** Family-level dispatch for the repaired Python-frame specialization.
      Generated adapters instantiate this theorem with source-derived
      [PyInstalledInput] records instead of re-proving the generic dispatch
      combinator for every CPython revision. *)
  Definition dispatch_call_ex_py_guarded (s : ExState) : ExOutcome :=
    if guard_call_ex_py_guarded s
    then specialized_call_ex_py s
    else generic_call_ex (deopt_ex s).

  Theorem dispatch_call_ex_py_guarded_matches_generic :
    forall s,
      ex_frame_contract s ->
      dispatch_call_ex_py_guarded s = generic_call_ex s.
  Proof.
    intros s Hcontract. unfold dispatch_call_ex_py_guarded.
    destruct (guard_call_ex_py_guarded s) eqn:Hguard.
    - apply call_ex_py_guarded_refinement; assumption.
    - reflexivity.
  Qed.

  Definition dispatch_call_ex_non_py (s : ExState) : ExOutcome :=
    if guard_call_ex_non_py s
    then specialized_call_ex_non_py s
    else generic_call_ex (deopt_ex s).

  Theorem dispatch_call_ex_non_py_matches_generic :
    forall s,
      ex_external_call_contract s ->
      dispatch_call_ex_non_py s = generic_call_ex s.
  Proof.
    intros s Hcontract. unfold dispatch_call_ex_non_py.
    destruct (guard_call_ex_non_py s) eqn:Hguard.
    - apply call_ex_non_py_refinement; assumption.
    - reflexivity.
  Qed.

  Definition ex_recursion_counterexample_function : py_function :=
    {| function_id := 73;
       function_exact := true;
       function_version := 1;
       function_arity := 0;
       function_generic_completion := CallReturned 29;
       function_frame_completion := CallReturned 29;
       function_default_vectorcall := true |}.

  Definition ex_recursion_counterexample : ExState :=
    {| ex_stack :=
         [VNull; VOther 4; VNull;
          VExactFunction ex_recursion_counterexample_function];
       ex_ip := 11;
       ex_exc := None;
       ex_events := [];
       ex_arguments := [];
       ex_callargs_exact_tuple := true;
       ex_tuple_conversion_error := None;
       ex_kwargs_exact_dict := true;
       ex_pep523_hooked := false;
       ex_recursion_remaining := 0;
       ex_generic_external_completion := CallReturned 29;
       ex_direct_external_completion := CallReturned 29;
       ex_periodic_exception := None |}.

  Theorem ex_recursion_counterexample_source_well_formed :
    ex_source_precondition ex_recursion_counterexample.
  Proof.
    eexists. split; [reflexivity|left; reflexivity].
  Qed.

  Theorem ex_recursion_counterexample_satisfies_frame_contract :
    ex_frame_contract ex_recursion_counterexample.
  Proof.
    intros view function Hdecode Hfunction.
    cbn in Hdecode. inversion Hdecode; subst view; clear Hdecode.
    cbn in Hfunction. inversion Hfunction; reflexivity.
  Qed.

  Theorem ex_extracted_guard_allows_recursion_counterexample :
    guard_call_ex_py ex_recursion_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem call_ex_py_extracted_guard_not_sufficient_for_refinement :
    ~ contextual_refinement
        (specialized_call_ex_py ex_recursion_counterexample)
        (generic_call_ex ex_recursion_counterexample).
  Proof. intros H; discriminate H. Qed.
End CPythonCallEx.

Print Assumptions CPythonCallEx.call_ex_py_guard_sufficient.
Print Assumptions CPythonCallEx.call_ex_py_refinement_in_safe_region.
Print Assumptions CPythonCallEx.call_ex_py_guarded_refinement.
Print Assumptions
  CPythonCallEx.call_ex_py_extracted_guard_not_sufficient_for_refinement.
Print Assumptions CPythonCallEx.call_ex_non_py_guard_sufficient.
Print Assumptions CPythonCallEx.call_ex_non_py_refinement.
Print Assumptions
  CPythonCallEx.call_ex_non_py_without_python_exclusion_refinement.
Print Assumptions CPythonCallEx.call_ex_non_py_deopt_preservation.
Print Assumptions CPythonCallEx.dispatch_call_ex_py_guarded_matches_generic.
Print Assumptions CPythonCallEx.dispatch_call_ex_non_py_matches_generic.
