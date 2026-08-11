From Stdlib Require Import List Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.

(** Proof-oriented semantics for CPython 3.15.0b4's [CALL_KW] family.

    The concrete operand [kwnames] is factored out of [kw_stack] and represented
    by [kw_names].  This keeps the shared call values unchanged while preserving
    keyword names in every observable call event.  [kw_oparg] counts explicit
    argument values, just as the C opcode does; it does not count the optional
    receiver.

    The model deliberately observes the recursion-limit check.  Generic
    [_DO_CALL_KW] enters an inlined Python frame through [start_frame], whose
    [_Py_EnterRecursivePy] can raise [RecursionError].  The specialized
    [_PUSH_FRAME] path performs no such check itself and therefore relies on an
    extracted [_CHECK_RECURSION_REMAINING] guard. *)
Module CPythonCallKw.
  Import CPythonCallPyExactArgs.

  Inductive kw_event : Type :=
  | EKeywordPythonCall
      (function : nat) (self : value) (args : list value)
      (names : list nat)
  | EKeywordPep523Hook
      (function : nat) (self : value) (args : list value)
      (names : list nat)
  | EKeywordExternalCall
      (callable : value) (self : value) (args : list value)
      (names : list nat).

  Record KwState : Type := {
    kw_stack : list value;
    kw_ip : nat;
    kw_exc : option exception;
    kw_events : list kw_event;
    kw_oparg : nat;
    kw_names : list nat;
    kw_cached_function_version : nat;
    kw_pep523_hooked : bool;
    kw_recursion_remaining : nat;
    kw_generic_external_completion : call_completion;
    kw_raw_external_completion : call_completion;
    kw_periodic_exception : option exception;
  }.

  Inductive KwOutcome : Type :=
  | KwNormal (state : KwState)
  | KwRaised (state : KwState)
  | KwDeoptimized (state : KwState).

  Record kw_call_view : Type := {
    kw_view_args : list value;
    kw_view_self : value;
    kw_view_callable : value;
    kw_view_rest : list value;
  }.

  Definition decode_kw_call (s : KwState) : option kw_call_view :=
    match split_at (kw_oparg s) (kw_stack s) with
    | Some (args, self :: callable :: rest) =>
        Some
          {| kw_view_args := args;
             kw_view_self := self;
             kw_view_callable := callable;
             kw_view_rest := rest |}
    | _ => None
    end.

  Definition expand_kw_bound_method_view
      (view : kw_call_view) (function : py_function)
      (receiver_payload : nat) : kw_call_view :=
    {| kw_view_args := kw_view_args view;
       kw_view_self := VArgument receiver_payload;
       kw_view_callable := VExactFunction function;
       kw_view_rest := kw_view_rest view |}.

  Definition normalize_kw_call_view
      (view : kw_call_view) : option (kw_call_view * py_function) :=
    match kw_view_callable view with
    | VExactFunction function => Some (view, function)
    | VExactBoundMethod function receiver_payload =>
        match kw_view_self view with
        | VNull =>
            Some
              (expand_kw_bound_method_view view function receiver_payload,
               function)
        | _ => None
        end
    | _ => None
    end.

  Definition with_kw_observation
      (s : KwState) (stack' : list value) (ip' : nat)
      (error : option exception) (events' : list kw_event) : KwState :=
    {| kw_stack := stack';
       kw_ip := ip';
       kw_exc := error;
       kw_events := events';
       kw_oparg := kw_oparg s;
       kw_names := kw_names s;
       kw_cached_function_version := kw_cached_function_version s;
       kw_pep523_hooked := kw_pep523_hooked s;
       kw_recursion_remaining := kw_recursion_remaining s;
       kw_generic_external_completion :=
         kw_generic_external_completion s;
       kw_raw_external_completion := kw_raw_external_completion s;
       kw_periodic_exception := kw_periodic_exception s |}.

  Definition complete_kw_python_call
      (s : KwState) (view : kw_call_view) (function : py_function)
      (completion : call_completion) : KwOutcome :=
    let observed_events := kw_events s ++
      [EKeywordPythonCall
         (function_id function) (kw_view_self view) (kw_view_args view)
         (kw_names s)] in
    match completion with
    | CallReturned result =>
        KwNormal
          (with_kw_observation s
            (VResult result :: kw_view_rest view) (S (kw_ip s)) None
            observed_events)
    | CallRaised error =>
        KwRaised
          (with_kw_observation s (kw_view_rest view) (kw_ip s)
            (Some error) observed_events)
    end.

  Definition complete_kw_pep523_call
      (s : KwState) (view : kw_call_view) (function : py_function)
      (completion : call_completion) : KwOutcome :=
    let observed_events := kw_events s ++
      [EKeywordPep523Hook
         (function_id function) (kw_view_self view) (kw_view_args view)
         (kw_names s)] in
    match completion with
    | CallReturned result =>
        KwNormal
          (with_kw_observation s
            (VResult result :: kw_view_rest view) (S (kw_ip s)) None
            observed_events)
    | CallRaised error =>
        KwRaised
          (with_kw_observation s (kw_view_rest view) (kw_ip s)
            (Some error) observed_events)
    end.

  Definition complete_kw_external_call
      (s : KwState) (view : kw_call_view)
      (completion : call_completion) : KwOutcome :=
    let observed_events := kw_events s ++
      [EKeywordExternalCall
         (kw_view_callable view) (kw_view_self view) (kw_view_args view)
         (kw_names s)] in
    match completion with
    | CallReturned result =>
        KwNormal
          (with_kw_observation s
            (VResult result :: kw_view_rest view) (S (kw_ip s)) None
            observed_events)
    | CallRaised error =>
        KwRaised
          (with_kw_observation s (kw_view_rest view) (kw_ip s)
            (Some error) observed_events)
    end.

  Definition raise_kw_without_pop
      (s : KwState) (error : exception) : KwOutcome :=
    KwRaised
      (with_kw_observation s (kw_stack s) (kw_ip s) (Some error)
        (kw_events s)).

  Definition raise_kw_recursion
      (s : KwState) (view : kw_call_view) (function : py_function)
      : KwOutcome :=
    KwRaised
      (with_kw_observation s (kw_view_rest view) (kw_ip s)
        (Some ERecursionError)
        (kw_events s ++
          [EKeywordPythonCall
             (function_id function) (kw_view_self view) (kw_view_args view)
             (kw_names s)])).

  Definition raise_kw_periodic
      (s : KwState) (error : exception) : KwState :=
    with_kw_observation s (kw_stack s) (kw_ip s) (Some error)
      (kw_events s).

  Definition apply_kw_periodic
      (pending : option exception) (outcome : KwOutcome) : KwOutcome :=
    match outcome with
    | KwNormal completed =>
        match pending with
        | Some error => KwRaised (raise_kw_periodic completed error)
        | None => KwNormal completed
        end
    | KwRaised failed => KwRaised failed
    | KwDeoptimized state => KwDeoptimized state
    end.

  Definition generic_kw_python_call
      (s : KwState) (view : kw_call_view) (function : py_function)
      : KwOutcome :=
    if negb (kw_pep523_hooked s) &&
       function_default_vectorcall function
    then
      match kw_recursion_remaining s with
      | O => raise_kw_recursion s view function
      | S _ =>
          complete_kw_python_call s view function
            (function_generic_completion function)
      end
    else
      if kw_pep523_hooked s then
        complete_kw_pep523_call s view function
          (function_generic_completion function)
      else complete_kw_python_call s view function
        (function_generic_completion function).

  (** Imaginary specification for generic [_DO_CALL_KW]. *)
  Definition generic_call_kw (s : KwState) : KwOutcome :=
    match decode_kw_call s with
    | Some view =>
        match normalize_kw_call_view view with
        | Some (normalized_view, function) =>
            generic_kw_python_call s normalized_view function
        | None =>
            apply_kw_periodic (kw_periodic_exception s)
              (complete_kw_external_call s view
                (kw_generic_external_completion s))
        end
    | None => raise_kw_without_pop s EStackUnderflow
    end.

  Definition kw_function_contract (function : py_function) : Prop :=
    function_default_vectorcall function = true /\
    function_frame_completion function =
      function_generic_completion function.

  Definition kw_cache_sound (s : KwState) : Prop :=
    forall view normalized_view function,
      decode_kw_call s = Some view ->
      normalize_kw_call_view view = Some (normalized_view, function) ->
      Nat.eqb
        (function_version function) (kw_cached_function_version s) = true ->
      kw_function_contract function.

  Definition kw_bytecode_well_formed (s : KwState) : Prop :=
    exists view,
      decode_kw_call s = Some view /\
      length (kw_names s) <=
        kw_oparg s + has_self (kw_view_self view).

  Definition guard_call_kw_py (s : KwState) : bool :=
    match decode_kw_call s with
    | Some view =>
        match kw_view_callable view with
        | VExactFunction function =>
            negb (kw_pep523_hooked s) &&
            (Nat.eqb
               (function_version function)
               (kw_cached_function_version s) &&
             Nat.ltb 1 (kw_recursion_remaining s))
        | _ => false
        end
    | None => false
    end.

  Definition kw_py_fast_path_precondition (s : KwState) : Prop :=
    exists view function,
      decode_kw_call s = Some view /\
      kw_view_callable view = VExactFunction function /\
      kw_pep523_hooked s = false /\
      Nat.eqb
        (function_version function) (kw_cached_function_version s) = true /\
      Nat.ltb 1 (kw_recursion_remaining s) = true.

  Definition trusted_kw_frame
      (s : KwState) (view : kw_call_view) (function : py_function)
      : KwOutcome :=
    complete_kw_python_call s view function
      (function_frame_completion function).

  Definition specialized_call_kw_py (s : KwState) : KwOutcome :=
    if guard_call_kw_py s then
      match decode_kw_call s with
      | Some view =>
          match kw_view_callable view with
          | VExactFunction function => trusted_kw_frame s view function
          | _ => raise_kw_without_pop s EInternalInvariant
          end
      | None => raise_kw_without_pop s EInternalInvariant
      end
    else KwDeoptimized s.

  Definition contextual_refinement
      (implementation specification : KwOutcome) : Prop :=
    implementation = specification.

  Theorem call_kw_py_guard_sufficient :
    forall s,
      guard_call_kw_py s = true ->
      kw_py_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_kw_py in Hguard.
    destruct (decode_kw_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (kw_view_callable view) as
      [function|method_function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hversion Hrecursion].
    exists view, function. repeat split; assumption.
  Qed.

  Theorem call_kw_py_refinement :
    forall s,
      kw_cache_sound s ->
      guard_call_kw_py s = true ->
      contextual_refinement
        (specialized_call_kw_py s) (generic_call_kw s).
  Proof.
    intros s Hsound Hguard.
    destruct (call_kw_py_guard_sufficient s Hguard)
      as (view & function & Hdecode & Hcallable & Hpep & Hversion & Hrec).
    pose proof
      (Hsound view view function Hdecode ltac:(
        unfold normalize_kw_call_view; rewrite Hcallable; reflexivity)
        Hversion) as [Hdefault Hcompletion].
    unfold contextual_refinement, specialized_call_kw_py.
    rewrite Hguard, Hdecode, Hcallable.
    unfold generic_call_kw. rewrite Hdecode.
    unfold normalize_kw_call_view. rewrite Hcallable.
    unfold generic_kw_python_call.
    rewrite Hpep, Hdefault. simpl.
    destruct (kw_recursion_remaining s) as [|remaining] eqn:Hremaining.
    - simpl in Hrec. discriminate.
    - destruct remaining as [|remaining'].
      + simpl in Hrec. discriminate.
      + unfold trusted_kw_frame. rewrite Hcompletion. reflexivity.
  Qed.

  Inductive KwPyGuardComponent : Type :=
  | KwPyPep523
  | KwPyCallableShape
  | KwPyFunctionVersion
  | KwPyRecursion.

  Definition kw_py_component_eqb
      (left right : KwPyGuardComponent) : bool :=
    match left, right with
    | KwPyPep523, KwPyPep523
    | KwPyCallableShape, KwPyCallableShape
    | KwPyFunctionVersion, KwPyFunctionVersion
    | KwPyRecursion, KwPyRecursion => true
    | _, _ => false
    end.

  Definition kw_py_retained
      (removed candidate : KwPyGuardComponent) : bool :=
    negb (kw_py_component_eqb removed candidate).

  Definition unchecked_kw_function_version_matches
      (s : KwState) (callable : value) : bool :=
    match callable with
    | VExactFunction function =>
        Nat.eqb
          (function_version function) (kw_cached_function_version s)
    | _ => true
    end.

  Definition guard_call_kw_py_without
      (removed : KwPyGuardComponent) (s : KwState) : bool :=
    match decode_kw_call s with
    | Some view =>
        let callable := kw_view_callable view in
        (if kw_py_retained removed KwPyPep523
         then negb (kw_pep523_hooked s) else true) &&
        (if kw_py_retained removed KwPyCallableShape
         then match callable with VExactFunction _ => true | _ => false end
         else true) &&
        (if kw_py_retained removed KwPyFunctionVersion
         then unchecked_kw_function_version_matches s callable else true) &&
        (if kw_py_retained removed KwPyRecursion
         then Nat.ltb 1 (kw_recursion_remaining s) else true)
    | None => false
    end.

  Definition specialized_call_kw_py_without
      (removed : KwPyGuardComponent) (s : KwState) : KwOutcome :=
    if guard_call_kw_py_without removed s then
      match decode_kw_call s with
      | Some view =>
          match kw_view_callable view with
          | VExactFunction function => trusted_kw_frame s view function
          | _ => raise_kw_without_pop s EInternalInvariant
          end
      | None => raise_kw_without_pop s EInternalInvariant
      end
    else KwDeoptimized s.

  Definition kw_guard_function
      (version generic_result frame_result : nat) : py_function :=
    {| function_id := 71;
       function_exact := true;
       function_version := version;
       function_arity := 0;
       function_generic_completion := CallReturned generic_result;
       function_frame_completion := CallReturned frame_result;
       function_default_vectorcall := true |}.

  Definition kw_py_guard_witness
      (removed : KwPyGuardComponent) : KwState :=
    let function :=
      match removed with
      | KwPyFunctionVersion => kw_guard_function 8 10 20
      | _ => kw_guard_function 7 10 10
      end in
    {| kw_stack :=
         match removed with
         | KwPyCallableShape => [VNull; VOther 99]
         | _ => [VNull; VExactFunction function]
         end;
       kw_ip := 5;
       kw_exc := None;
       kw_events := [];
       kw_oparg := 0;
       kw_names := [];
       kw_cached_function_version := 7;
       kw_pep523_hooked :=
         match removed with KwPyPep523 => true | _ => false end;
       kw_recursion_remaining :=
         match removed with KwPyRecursion => 0 | _ => 2 end;
       kw_generic_external_completion := CallReturned 10;
       kw_raw_external_completion := CallReturned 10;
       kw_periodic_exception := None |}.

  Theorem call_kw_py_guard_necessary :
    forall removed,
      guard_call_kw_py_without removed (kw_py_guard_witness removed) = true /\
      guard_call_kw_py (kw_py_guard_witness removed) = false /\
      ~ contextual_refinement
          (specialized_call_kw_py_without removed
            (kw_py_guard_witness removed))
          (generic_call_kw (kw_py_guard_witness removed)).
  Proof.
    intros removed. destruct removed;
      repeat split; try reflexivity; intros H; discriminate H.
  Qed.

  Definition deopt_kw (s : KwState) : KwState := s.

  Theorem call_kw_py_deopt_preservation :
    forall s,
      guard_call_kw_py s = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw s)) (generic_call_kw s).
  Proof. reflexivity. Qed.

  Definition guard_call_kw_bound_method (s : KwState) : bool :=
    match decode_kw_call s with
    | Some view =>
        match kw_view_self view, kw_view_callable view with
        | VNull, VExactBoundMethod function _ =>
            negb (kw_pep523_hooked s) &&
            Nat.eqb
              (function_version function)
              (kw_cached_function_version s)
        | _, _ => false
        end
    | None => false
    end.

  Definition kw_bound_method_fast_path_precondition (s : KwState) : Prop :=
    exists view function receiver,
      decode_kw_call s = Some view /\
      kw_view_self view = VNull /\
      kw_view_callable view = VExactBoundMethod function receiver /\
      kw_pep523_hooked s = false /\
      Nat.eqb
        (function_version function) (kw_cached_function_version s) = true.

  Definition specialized_call_kw_bound_method
      (s : KwState) : KwOutcome :=
    if guard_call_kw_bound_method s then
      match decode_kw_call s with
      | Some view =>
          match kw_view_self view, kw_view_callable view with
          | VNull, VExactBoundMethod function receiver =>
              trusted_kw_frame s
                (expand_kw_bound_method_view view function receiver)
                function
          | _, _ => raise_kw_without_pop s EInternalInvariant
          end
      | None => raise_kw_without_pop s EInternalInvariant
      end
    else KwDeoptimized s.

  Theorem call_kw_bound_method_guard_sufficient :
    forall s,
      guard_call_kw_bound_method s = true ->
      kw_bound_method_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_kw_bound_method in Hguard.
    destruct (decode_kw_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (kw_view_self view) eqn:Hself; try discriminate.
    destruct (kw_view_callable view) as
      [direct|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hversion].
    apply negb_true_iff in Hpep.
    exists view, function, receiver. repeat split; assumption.
  Qed.

  Theorem call_kw_bound_method_refinement_in_safe_region :
    forall s,
      kw_cache_sound s ->
      guard_call_kw_bound_method s = true ->
      Nat.ltb 0 (kw_recursion_remaining s) = true ->
      contextual_refinement
        (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof.
    intros s Hsound Hguard Hrecursion.
    destruct (call_kw_bound_method_guard_sufficient s Hguard)
      as (view & function & receiver & Hdecode & Hself & Hcallable &
          Hpep & Hversion).
    pose proof
      (Hsound view (expand_kw_bound_method_view view function receiver)
        function Hdecode ltac:(
          unfold normalize_kw_call_view; rewrite Hcallable, Hself;
          reflexivity) Hversion) as [Hdefault Hcompletion].
    unfold contextual_refinement, specialized_call_kw_bound_method.
    rewrite Hguard, Hdecode, Hself, Hcallable.
    unfold generic_call_kw. rewrite Hdecode.
    unfold normalize_kw_call_view. rewrite Hcallable, Hself.
    unfold generic_kw_python_call.
    rewrite Hpep, Hdefault. simpl.
    destruct (kw_recursion_remaining s); simpl in Hrecursion;
      try discriminate.
    unfold trusted_kw_frame. rewrite Hcompletion. reflexivity.
  Qed.

  Theorem call_kw_bound_method_deopt_preservation :
    forall s,
      guard_call_kw_bound_method s = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw s)) (generic_call_kw s).
  Proof. reflexivity. Qed.

  (** Semantics selected when the extracted bound-method macro contains the
      same recursion-budget guard as the direct Python keyword-call path. *)
  Definition guard_call_kw_bound_method_guarded (s : KwState) : bool :=
    guard_call_kw_bound_method s &&
    Nat.ltb 1 (kw_recursion_remaining s).

  Definition kw_bound_method_guarded_fast_path_precondition
      (s : KwState) : Prop :=
    kw_bound_method_fast_path_precondition s /\
    Nat.ltb 1 (kw_recursion_remaining s) = true.

  Theorem call_kw_bound_method_guarded_guard_sufficient :
    forall s,
      guard_call_kw_bound_method_guarded s = true ->
      kw_bound_method_guarded_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_kw_bound_method_guarded in Hguard.
    apply andb_true_iff in Hguard as [Hbound Hrecursion].
    split.
    - apply call_kw_bound_method_guard_sufficient. exact Hbound.
    - exact Hrecursion.
  Qed.

  Theorem call_kw_bound_method_guarded_refinement :
    forall s,
      kw_cache_sound s ->
      guard_call_kw_bound_method_guarded s = true ->
      contextual_refinement
        (specialized_call_kw_bound_method s) (generic_call_kw s).
  Proof.
    intros s Hsound Hguard.
    unfold guard_call_kw_bound_method_guarded in Hguard.
    apply andb_true_iff in Hguard as [Hbound Hrecursion].
    apply call_kw_bound_method_refinement_in_safe_region; try assumption.
    apply Nat.ltb_lt. apply Nat.ltb_lt in Hrecursion. lia.
  Qed.

  Definition dispatch_call_kw_bound_method_guarded
      (s : KwState) : KwOutcome :=
    if guard_call_kw_bound_method_guarded s
    then specialized_call_kw_bound_method s
    else generic_call_kw (deopt_kw s).

  Theorem dispatch_call_kw_bound_method_guarded_matches_generic :
    forall s,
      kw_cache_sound s ->
      dispatch_call_kw_bound_method_guarded s = generic_call_kw s.
  Proof.
    intros s Hsound. unfold dispatch_call_kw_bound_method_guarded.
    destruct (guard_call_kw_bound_method_guarded s) eqn:Hguard.
    - apply call_kw_bound_method_guarded_refinement; assumption.
    - reflexivity.
  Qed.

  Theorem call_kw_bound_method_guarded_deopt_preservation :
    forall s,
      guard_call_kw_bound_method_guarded s = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw s)) (generic_call_kw s).
  Proof. reflexivity. Qed.

  (** A component-wise semantics for the repaired
      [CALL_KW_BOUND_METHOD] guard.  [PyMethodObject.im_func] may contain an
      arbitrary callable, so method exactness and the nested Python-function
      check are deliberately represented as separate facts. *)
  Inductive KwBoundGuardComponent : Type :=
  | KwBoundPep523
  | KwBoundMethodShape
  | KwBoundFunctionShape
  | KwBoundFunctionVersion
  | KwBoundSelfNull
  | KwBoundRecursion.

  Definition kw_bound_component_eqb
      (left right : KwBoundGuardComponent) : bool :=
    match left, right with
    | KwBoundPep523, KwBoundPep523
    | KwBoundMethodShape, KwBoundMethodShape
    | KwBoundFunctionShape, KwBoundFunctionShape
    | KwBoundFunctionVersion, KwBoundFunctionVersion
    | KwBoundSelfNull, KwBoundSelfNull
    | KwBoundRecursion, KwBoundRecursion => true
    | _, _ => false
    end.

  Definition kw_bound_retained
      (removed candidate : KwBoundGuardComponent) : bool :=
    negb (kw_bound_component_eqb removed candidate).

  Record KwBoundMutationState : Type := {
    kw_bound_base : KwState;
    kw_bound_method_exact : bool;
    kw_bound_function : option py_function;
    kw_bound_receiver : nat;
    kw_bound_self_is_null : bool;
  }.

  Definition kw_bound_original_callable
      (input : KwBoundMutationState) : value :=
    if kw_bound_method_exact input then
      match kw_bound_function input with
      | Some function =>
          VExactBoundMethod function (kw_bound_receiver input)
      | None => VOther 98
      end
    else VOther 99.

  Definition kw_bound_original_self
      (input : KwBoundMutationState) : value :=
    if kw_bound_self_is_null input then VNull else VArgument 97.

  Definition kw_bound_original_view
      (input : KwBoundMutationState) : kw_call_view :=
    {| kw_view_args := [];
       kw_view_self := kw_bound_original_self input;
       kw_view_callable := kw_bound_original_callable input;
       kw_view_rest := [] |}.

  Definition kw_bound_expanded_view
      (input : KwBoundMutationState) (function : py_function)
      : kw_call_view :=
    {| kw_view_args := [];
       kw_view_self := VArgument (kw_bound_receiver input);
       kw_view_callable := VExactFunction function;
       kw_view_rest := [] |}.

  Definition kw_bound_function_version_matches
      (input : KwBoundMutationState) : bool :=
    match kw_bound_function input with
    | Some function =>
        Nat.eqb (function_version function)
          (kw_cached_function_version (kw_bound_base input))
    | None => true
    end.

  Definition kw_bound_function_present
      (input : KwBoundMutationState) : bool :=
    match kw_bound_function input with Some _ => true | None => false end.

  Definition guard_kw_bound_candidate_without
      (removed : KwBoundGuardComponent)
      (input : KwBoundMutationState) : bool :=
    let base := kw_bound_base input in
    (if kw_bound_retained removed KwBoundPep523
     then negb (kw_pep523_hooked base) else true) &&
    (if kw_bound_retained removed KwBoundMethodShape
     then kw_bound_method_exact input else true) &&
    (if kw_bound_retained removed KwBoundFunctionShape
     then kw_bound_function_present input else true) &&
    (if kw_bound_retained removed KwBoundFunctionVersion
     then kw_bound_function_version_matches input else true) &&
    (if kw_bound_retained removed KwBoundSelfNull
     then kw_bound_self_is_null input else true) &&
    (if kw_bound_retained removed KwBoundRecursion
     then Nat.ltb 1 (kw_recursion_remaining base) else true).

  Definition guard_kw_bound_candidate
      (input : KwBoundMutationState) : bool :=
    let base := kw_bound_base input in
    negb (kw_pep523_hooked base) &&
    kw_bound_method_exact input &&
    kw_bound_function_present input &&
    kw_bound_function_version_matches input &&
    kw_bound_self_is_null input &&
    Nat.ltb 1 (kw_recursion_remaining base).

  Definition generic_kw_bound_candidate
      (input : KwBoundMutationState) : KwOutcome :=
    let base := kw_bound_base input in
    if kw_bound_method_exact input && kw_bound_self_is_null input then
      match kw_bound_function input with
      | Some function =>
          generic_kw_python_call base
            (kw_bound_expanded_view input function) function
      | None =>
          apply_kw_periodic (kw_periodic_exception base)
            (complete_kw_external_call base
              (kw_bound_original_view input)
              (kw_generic_external_completion base))
      end
    else
      apply_kw_periodic (kw_periodic_exception base)
        (complete_kw_external_call base
          (kw_bound_original_view input)
          (kw_generic_external_completion base)).

  Definition specialized_kw_bound_candidate_without
      (removed : KwBoundGuardComponent)
      (input : KwBoundMutationState) : KwOutcome :=
    let base := kw_bound_base input in
    if guard_kw_bound_candidate_without removed input then
      match kw_bound_function input with
      | Some function =>
          trusted_kw_frame base
            (kw_bound_expanded_view input function) function
      | None => raise_kw_without_pop base EInternalInvariant
      end
    else KwDeoptimized base.

  Definition kw_bound_guard_function
      (version generic_result frame_result : nat) : py_function :=
    {| function_id := 79;
       function_exact := true;
       function_version := version;
       function_arity := 0;
       function_generic_completion := CallReturned generic_result;
       function_frame_completion := CallReturned frame_result;
       function_default_vectorcall := true |}.

  Definition kw_bound_guard_witness
      (removed : KwBoundGuardComponent) : KwBoundMutationState :=
    let function :=
      match removed with
      | KwBoundFunctionVersion => kw_bound_guard_function 8 10 20
      | _ => kw_bound_guard_function 7 10 10
      end in
    let base :=
      {| kw_stack := [];
         kw_ip := 5;
         kw_exc := None;
         kw_events := [];
         kw_oparg := 0;
         kw_names := [];
         kw_cached_function_version := 7;
         kw_pep523_hooked :=
           match removed with KwBoundPep523 => true | _ => false end;
         kw_recursion_remaining :=
           match removed with KwBoundRecursion => 0 | _ => 2 end;
         kw_generic_external_completion := CallReturned 10;
         kw_raw_external_completion := CallReturned 10;
         kw_periodic_exception := None |} in
    {| kw_bound_base := base;
       kw_bound_method_exact :=
         match removed with KwBoundMethodShape => false | _ => true end;
       kw_bound_function :=
         match removed with
         | KwBoundFunctionShape => None
         | _ => Some function
         end;
       kw_bound_receiver := 96;
       kw_bound_self_is_null :=
         match removed with KwBoundSelfNull => false | _ => true end |}.

  Theorem call_kw_bound_guard_necessary :
    forall removed,
      guard_kw_bound_candidate_without removed
        (kw_bound_guard_witness removed) = true /\
      guard_kw_bound_candidate (kw_bound_guard_witness removed) = false /\
      ~ contextual_refinement
          (specialized_kw_bound_candidate_without removed
            (kw_bound_guard_witness removed))
          (generic_kw_bound_candidate (kw_bound_guard_witness removed)).
  Proof.
    intros removed. destruct removed;
      repeat split; try reflexivity; intros H; discriminate H.
  Qed.

  Definition is_not_python_kw_callable (callable : value) : bool :=
    match callable with
    | VExactFunction _ | VExactBoundMethod _ _ => false
    | _ => true
    end.

  Inductive KwNonPyExclusion : Type :=
  | ExcludeKwPyFunction
  | ExcludeKwBoundMethod.

  Definition kw_non_py_exclusion_eqb
      (left right : KwNonPyExclusion) : bool :=
    match left, right with
    | ExcludeKwPyFunction, ExcludeKwPyFunction
    | ExcludeKwBoundMethod, ExcludeKwBoundMethod => true
    | _, _ => false
    end.

  Definition is_not_python_kw_callable_without
      (removed : KwNonPyExclusion) (callable : value) : bool :=
    match callable with
    | VExactFunction _ =>
        kw_non_py_exclusion_eqb removed ExcludeKwPyFunction
    | VExactBoundMethod _ _ =>
        kw_non_py_exclusion_eqb removed ExcludeKwBoundMethod
    | _ => true
    end.

  Definition guard_call_kw_non_py (s : KwState) : bool :=
    match decode_kw_call s with
    | Some view => is_not_python_kw_callable (kw_view_callable view)
    | None => false
    end.

  Definition guard_call_kw_non_py_without
      (removed : KwNonPyExclusion) (s : KwState) : bool :=
    match decode_kw_call s with
    | Some view =>
        is_not_python_kw_callable_without removed
          (kw_view_callable view)
    | None => false
    end.

  Definition kw_non_py_fast_path_precondition (s : KwState) : Prop :=
    exists view,
      decode_kw_call s = Some view /\
      is_not_python_kw_callable (kw_view_callable view) = true.

  Definition specialized_call_kw_non_py (s : KwState) : KwOutcome :=
    if guard_call_kw_non_py s then
      match decode_kw_call s with
      | Some view =>
          apply_kw_periodic (kw_periodic_exception s)
            (complete_kw_external_call s view
              (kw_raw_external_completion s))
      | None => raise_kw_without_pop s EInternalInvariant
      end
    else KwDeoptimized s.

  Definition kw_external_vectorcall_contract (s : KwState) : Prop :=
    kw_raw_external_completion s = kw_generic_external_completion s.

  (** [_Py_VectorCall_StackRefSteal] dispatches exact Python functions and
      exact bound methods back through their normal vectorcall functions.
      Consequently their user-visible call event is the same Python event as
      generic [_DO_CALL_KW], rather than an opaque external event.  The extra
      periodic poll is unobservable in this profile because signal handling is
      excluded. *)
  Definition raw_kw_vectorcall
      (s : KwState) (view : kw_call_view) : KwOutcome :=
    match normalize_kw_call_view view with
    | Some (normalized_view, function) =>
        generic_kw_python_call s normalized_view function
    | None =>
        apply_kw_periodic (kw_periodic_exception s)
          (complete_kw_external_call s view
            (kw_raw_external_completion s))
    end.

  Definition specialized_call_kw_non_py_without
      (removed : KwNonPyExclusion) (s : KwState) : KwOutcome :=
    if guard_call_kw_non_py_without removed s then
      match decode_kw_call s with
      | Some view => raw_kw_vectorcall s view
      | None => raise_kw_without_pop s EInternalInvariant
      end
    else KwDeoptimized s.

  Theorem call_kw_non_py_guard_sufficient :
    forall s,
      guard_call_kw_non_py s = true ->
      kw_non_py_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_kw_non_py in Hguard.
    destruct (decode_kw_call s) as [view|] eqn:Hdecode; try discriminate.
    exists view. split; assumption.
  Qed.

  Theorem call_kw_non_py_refinement :
    forall s,
      kw_external_vectorcall_contract s ->
      guard_call_kw_non_py s = true ->
      contextual_refinement
        (specialized_call_kw_non_py s) (generic_call_kw s).
  Proof.
    intros s Hcontract Hguard.
    destruct (call_kw_non_py_guard_sufficient s Hguard)
      as [view [Hdecode Hnonpy]].
    unfold contextual_refinement, specialized_call_kw_non_py,
      generic_call_kw.
    rewrite Hguard, Hdecode.
    destruct (kw_view_callable view) eqn:Hcallable;
      simpl in Hnonpy; try discriminate;
      unfold normalize_kw_call_view; rewrite Hcallable;
      rewrite Hcontract; reflexivity.
  Qed.

  Theorem call_kw_non_py_without_refinement :
    forall s removed,
      kw_external_vectorcall_contract s ->
      guard_call_kw_non_py_without removed s = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without removed s)
        (generic_call_kw s).
  Proof.
    intros s removed Hcontract Hguard.
    unfold guard_call_kw_non_py_without in Hguard.
    destruct (decode_kw_call s) as [view|] eqn:Hdecode;
      try discriminate.
    unfold contextual_refinement,
      specialized_call_kw_non_py_without.
    unfold guard_call_kw_non_py_without.
    rewrite Hdecode, Hguard.
    unfold generic_call_kw. rewrite Hdecode.
    unfold raw_kw_vectorcall.
    destruct (normalize_kw_call_view view) as [[normalized function]|]
      eqn:Hnormalize; simpl; try reflexivity.
    rewrite Hcontract. reflexivity.
  Qed.

  Theorem call_kw_non_py_deopt_preservation :
    forall s,
      guard_call_kw_non_py s = false ->
      contextual_refinement
        (generic_call_kw (deopt_kw s)) (generic_call_kw s).
  Proof. reflexivity. Qed.

  Definition dispatch_call_kw_py (s : KwState) : KwOutcome :=
    if guard_call_kw_py s
    then specialized_call_kw_py s
    else generic_call_kw (deopt_kw s).

  Theorem dispatch_call_kw_py_matches_generic :
    forall s,
      kw_cache_sound s ->
      dispatch_call_kw_py s = generic_call_kw s.
  Proof.
    intros s Hsound. unfold dispatch_call_kw_py.
    destruct (guard_call_kw_py s) eqn:Hguard.
    - apply call_kw_py_refinement; assumption.
    - reflexivity.
  Qed.

  Definition dispatch_call_kw_non_py (s : KwState) : KwOutcome :=
    if guard_call_kw_non_py s
    then specialized_call_kw_non_py s
    else generic_call_kw (deopt_kw s).

  Theorem dispatch_call_kw_non_py_matches_generic :
    forall s,
      kw_external_vectorcall_contract s ->
      dispatch_call_kw_non_py s = generic_call_kw s.
  Proof.
    intros s Hcontract. unfold dispatch_call_kw_non_py.
    destruct (guard_call_kw_non_py s) eqn:Hguard.
    - apply call_kw_non_py_refinement; assumption.
    - reflexivity.
  Qed.

  Definition recursion_counterexample_function : py_function :=
    {| function_id := 41;
       function_exact := true;
       function_version := 7;
       function_arity := 0;
       function_generic_completion := CallReturned 19;
       function_frame_completion := CallReturned 19;
       function_default_vectorcall := true |}.

  Definition bound_method_recursion_counterexample : KwState :=
    {| kw_stack :=
         [VNull; VExactBoundMethod recursion_counterexample_function 23];
       kw_ip := 5;
       kw_exc := None;
       kw_events := [];
       kw_oparg := 0;
       kw_names := [];
       kw_cached_function_version := 7;
       kw_pep523_hooked := false;
       kw_recursion_remaining := 0;
       kw_generic_external_completion := CallReturned 19;
       kw_raw_external_completion := CallReturned 19;
       kw_periodic_exception := None |}.

  Theorem bound_method_extracted_guard_allows_recursion_counterexample :
    guard_call_kw_bound_method bound_method_recursion_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem bound_method_recursion_counterexample_is_cache_sound :
    kw_cache_sound bound_method_recursion_counterexample.
  Proof.
    intros view normalized function Hdecode Hnormalize Hversion.
    cbn in Hdecode. inversion Hdecode; subst view; clear Hdecode.
    cbn in Hnormalize. inversion Hnormalize; subst normalized function.
    split; reflexivity.
  Qed.

  Theorem call_kw_bound_method_extracted_guard_not_sufficient_for_refinement :
    ~ contextual_refinement
        (specialized_call_kw_bound_method
          bound_method_recursion_counterexample)
        (generic_call_kw bound_method_recursion_counterexample).
  Proof. intros H; discriminate H. Qed.
End CPythonCallKw.

Print Assumptions CPythonCallKw.call_kw_py_guard_sufficient.
Print Assumptions CPythonCallKw.call_kw_py_refinement.
Print Assumptions CPythonCallKw.call_kw_py_guard_necessary.
Print Assumptions CPythonCallKw.call_kw_py_deopt_preservation.
Print Assumptions CPythonCallKw.call_kw_bound_method_guard_sufficient.
Print Assumptions
  CPythonCallKw.call_kw_bound_method_refinement_in_safe_region.
Print Assumptions
  CPythonCallKw.call_kw_bound_method_guarded_refinement.
Print Assumptions
  CPythonCallKw.call_kw_bound_method_extracted_guard_not_sufficient_for_refinement.
Print Assumptions CPythonCallKw.call_kw_non_py_guard_sufficient.
Print Assumptions CPythonCallKw.call_kw_non_py_refinement.
Print Assumptions CPythonCallKw.call_kw_non_py_without_refinement.
Print Assumptions CPythonCallKw.call_kw_non_py_deopt_preservation.
Print Assumptions CPythonCallKw.dispatch_call_kw_py_matches_generic.
Print Assumptions CPythonCallKw.dispatch_call_kw_non_py_matches_generic.
