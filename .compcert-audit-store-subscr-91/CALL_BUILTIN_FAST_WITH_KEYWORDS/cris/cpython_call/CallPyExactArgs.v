From Stdlib Require Import List Bool Arith Lia.

Import ListNotations.

(** Hybrid logical model for CPython 3.15.0b4's [CALL_PY_EXACT_ARGS].
    The concrete interpreter-frame representation, reference counting,
    allocation failure, free-threaded execution, tracing/profiling, Tier 2,
    signals, and the body of the called Python function remain outside this
    initial proof profile. *)
Module CPythonCallPyExactArgs.
  Inductive exception : Type :=
  | ETypeError
  | EStackUnderflow
  | ERecursionError
  | EInternalInvariant.

  (** Outcome of Python argument binding plus eventual function execution.
      General calls can raise while [_PyEvalFramePushAndInit] binds defaults
      and arguments, so the hybrid frame contract must be outcome-bearing. *)
  Inductive call_completion : Type :=
  | CallReturned (payload : nat)
  | CallRaised (error : exception).

  Record py_function : Type := {
    function_id : nat;
    (** [false] represents a non-Python callable stored in an otherwise exact
        bound-method object.  CPython's method object layout permits the raw
        [im_func] pointer to be observed before [_CHECK_METHOD_VERSION]
        rejects it with [PyFunction_Check]. *)
    function_exact : bool;
    function_version : nat;
    function_arity : nat;
    function_generic_completion : call_completion;
    function_frame_completion : call_completion;
    function_default_vectorcall : bool;
  }.

  Inductive value : Type :=
  | VExactFunction (function : py_function)
  | VExactBoundMethod (function : py_function) (receiver_payload : nat)
  | VArgument (payload : nat)
  | VNull
  | VResult (payload : nat)
  | VOther (tag : nat).

  Inductive event : Type :=
  | EPythonCall (function : nat) (self : value) (args : list value)
  | EPep523Hook (function : nat) (self : value) (args : list value)
  | EExternalCall (callable : value) (self : value) (args : list value).

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    oparg : nat;
    cached_function_version : nat;
    pep523_hooked : bool;
    frame_stack_space : bool;
    recursion_remaining : nat;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Record call_view : Type := {
    view_args : list value;
    view_self : value;
    view_callable : value;
    view_rest : list value;
  }.

  Fixpoint split_at (count : nat) (values : list value)
      : option (list value * list value) :=
    match count, values with
    | O, _ => Some ([], values)
    | S count', value :: rest =>
        match split_at count' rest with
        | Some (prefix, suffix) => Some (value :: prefix, suffix)
        | None => None
        end
    | S _, [] => None
    end.

  Definition decode_call (s : State) : option call_view :=
    match split_at (oparg s) (stack s) with
    | Some (args, self :: callable :: rest) =>
        Some
          {| view_args := args;
             view_self := self;
             view_callable := callable;
             view_rest := rest |}
    | _ => None
    end.

  Definition has_self (self : value) : nat :=
    match self with
    | VNull => 0
    | _ => 1
    end.

  Definition expand_bound_method_view
      (view : call_view) (function : py_function) (receiver_payload : nat)
      : call_view :=
    {| view_args := view_args view;
       view_self := VArgument receiver_payload;
       view_callable := VExactFunction function;
       view_rest := view_rest view |}.

  (** Both exact Python functions and exact bound methods normalize to the
      same function/self/argument call.  The latter construction makes the
      CPython [PyMethod_Type] invariant explicit: [im_self] is non-NULL. *)
  Definition normalize_call_view
      (view : call_view) : option (call_view * py_function) :=
    match view_callable view with
    | VExactFunction function => Some (view, function)
    | VExactBoundMethod function receiver_payload =>
        match view_self view with
        | VNull =>
            Some
              (expand_bound_method_view view function receiver_payload,
               function)
        | _ => None
        end
    | _ => None
    end.

  Definition complete_call_with_event
      (s : State) (view : call_view) (function : py_function)
      (observed_event : event) (completion : call_completion) : Outcome :=
    let observed_events := events s ++ [observed_event] in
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

  Definition complete_call
      (s : State) (view : call_view) (function : py_function)
      (completion : call_completion) : Outcome :=
    complete_call_with_event s view function
      (EPythonCall
        (function_id function) (view_self view) (view_args view))
      completion.

  Definition complete_pep523_call
      (s : State) (view : call_view) (function : py_function)
      (completion : call_completion) : Outcome :=
    complete_call_with_event s view function
      (EPep523Hook
        (function_id function) (view_self view) (view_args view))
      completion.

  Definition complete_external_call
      (s : State) (view : call_view) (function : py_function)
      (completion : call_completion) : Outcome :=
    complete_call_with_event s view function
      (EExternalCall
        (view_callable view) (view_self view) (view_args view))
      completion.

  Definition raise_without_pop (s : State) (error : exception) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         exc := Some error;
         events := events s;
         oparg := oparg s;
         cached_function_version := cached_function_version s;
         pep523_hooked := pep523_hooked s;
         frame_stack_space := frame_stack_space s;
         recursion_remaining := recursion_remaining s |}.

  (** Imaginary specification for generic vectorcall execution. *)
  Definition generic_call (s : State) : Outcome :=
    match decode_call s with
    | Some view =>
        match normalize_call_view view with
        | Some (normalized_view, function) =>
            if Nat.eqb (recursion_remaining s) 0 then
              raise_without_pop s ERecursionError
            else if pep523_hooked s then
              complete_pep523_call s normalized_view function
                (function_generic_completion function)
            else if function_default_vectorcall function then
              complete_call s normalized_view function
                (function_generic_completion function)
            else complete_external_call s normalized_view function
              (function_generic_completion function)
        | _ => raise_without_pop s ETypeError
        end
    | None => raise_without_pop s EStackUnderflow
    end.

  Definition guard_call_py_exact_args (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            negb (pep523_hooked s) &&
            (Nat.eqb
               (function_version function)
               (cached_function_version s) &&
             (Nat.eqb
                (function_arity function)
                (oparg s + has_self (view_self view)) &&
              (frame_stack_space s && Nat.ltb 1 (recursion_remaining s))))
        | _ => false
        end
    | None => false
    end.

  Definition fast_path_precondition (s : State) : Prop :=
    exists view function,
      decode_call s = Some view /\
      view_callable view = VExactFunction function /\
      pep523_hooked s = false /\
      Nat.eqb
        (function_version function) (cached_function_version s) = true /\
      Nat.eqb
        (function_arity function)
        (oparg s + has_self (view_self view)) = true /\
      frame_stack_space s = true /\
      Nat.ltb 1 (recursion_remaining s) = true.

  (** Cache stability and frame execution are separate semantic boundaries.
      Function-version invalidation can establish the former from source;
      argument transfer and eventual frame completion remain the latter. *)
  Definition function_cache_contract (function : py_function) : Prop :=
    function_default_vectorcall function = true.

  Definition function_frame_contract (function : py_function) : Prop :=
    function_frame_completion function = function_generic_completion function.

  Definition function_call_contract (function : py_function) : Prop :=
    function_cache_contract function /\ function_frame_contract function.

  Definition call_cache_sound (s : State) : Prop :=
    forall view normalized_view function,
      decode_call s = Some view ->
      normalize_call_view view = Some (normalized_view, function) ->
      Nat.eqb
        (function_version function) (cached_function_version s) = true ->
      function_call_contract function.

  Definition call_version_cache_sound (s : State) : Prop :=
    forall view normalized_view function,
      decode_call s = Some view ->
      normalize_call_view view = Some (normalized_view, function) ->
      Nat.eqb
        (function_version function) (cached_function_version s) = true ->
      function_cache_contract function.

  Definition call_frame_sound (s : State) : Prop :=
    forall view normalized_view function,
      decode_call s = Some view ->
      normalize_call_view view = Some (normalized_view, function) ->
      Nat.eqb
        (function_version function) (cached_function_version s) = true ->
      function_frame_contract function.

  Theorem call_cache_sound_from_components :
    forall s,
      call_version_cache_sound s ->
      call_frame_sound s ->
      call_cache_sound s.
  Proof.
    intros s Hcache Hframe view normalized_view function
      Hdecode Hnormalize Hversion.
    split.
    - exact (Hcache view normalized_view function
        Hdecode Hnormalize Hversion).
    - exact (Hframe view normalized_view function
        Hdecode Hnormalize Hversion).
  Qed.

  (** Source extraction represents the closed function-version lifecycle by
      two cases: the selected field is unchanged, or mutation first writes
      the distinguished cleared version.  The CompCert certificate maps this
      source trace to its integer/list observation and proves that a valid
      matching cache excludes the invalidated case. *)
  Inductive function_version_cache_history
      (cached_version : nat) (installed_default_vectorcall : bool)
      : py_function -> Prop :=
  | function_version_cache_unchanged :
      forall function,
        function_version function = cached_version ->
        function_default_vectorcall function =
          installed_default_vectorcall ->
        function_version_cache_history
          cached_version installed_default_vectorcall function
  | function_version_cache_invalidated :
      forall function,
        function_version function = 1 ->
        function_version_cache_history
          cached_version installed_default_vectorcall function.

  (** Imaginary specification for [_PyFrame_PushUnchecked], argument transfer,
      [_SAVE_RETURN_OFFSET], and [_PUSH_FRAME], observed through eventual call
      completion. *)
  Definition trusted_exact_args_frame
      (s : State) (view : call_view) (function : py_function) : Outcome :=
    complete_call s view function (function_frame_completion function).

  Definition deopt (s : State) : State := s.

  Definition specialized_call_py_exact_args (s : State) : Outcome :=
    if guard_call_py_exact_args s then
      match decode_call s with
      | Some view =>
          match view_callable view with
          | VExactFunction function => trusted_exact_args_frame s view function
          | _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Lemma recursion_guard_implies_nonzero :
    forall remaining,
      Nat.ltb 1 remaining = true ->
      Nat.eqb remaining 0 = false.
  Proof.
    intros remaining Hremaining.
    apply Nat.eqb_neq. apply Nat.ltb_lt in Hremaining. lia.
  Qed.

  Theorem call_py_exact_args_guard_sufficient :
    forall s,
      guard_call_py_exact_args s = true ->
      fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_py_exact_args in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|method_function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hversion Hrest].
    apply andb_true_iff in Hrest as [Harity Hrest].
    apply andb_true_iff in Hrest as [Hspace Hrecursion].
    exists view, function.
    repeat split; assumption.
  Qed.

  Theorem call_py_exact_args_refinement :
    forall s,
      call_cache_sound s ->
      guard_call_py_exact_args s = true ->
      contextual_refinement
        (specialized_call_py_exact_args s)
        (generic_call s).
  Proof.
    intros s Hsound Hguard.
    destruct (call_py_exact_args_guard_sufficient s Hguard)
      as (view & function & Hdecode & Hcallable & Hpep & Hversion &
          Harity & Hspace & Hrecursion).
    pose proof
      (Hsound view view function Hdecode ltac:(
        unfold normalize_call_view; rewrite Hcallable; reflexivity) Hversion)
      as [Hvectorcall Hresult].
    unfold contextual_refinement, specialized_call_py_exact_args.
    rewrite Hguard, Hdecode, Hcallable.
    unfold generic_call.
    rewrite Hdecode.
    unfold normalize_call_view.
    rewrite Hcallable.
    unfold trusted_exact_args_frame.
    rewrite Hresult.
    rewrite (recursion_guard_implies_nonzero _ Hrecursion), Hpep,
      Hvectorcall.
    reflexivity.
  Qed.

  Theorem call_py_exact_args_deopt_preservation :
    forall s,
      guard_call_py_exact_args s = false ->
      contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. reflexivity. Qed.

  Definition dispatch_call_py_exact_args (s : State) : Outcome :=
    if guard_call_py_exact_args s
    then specialized_call_py_exact_args s
    else generic_call (deopt s).

  Theorem dispatch_call_py_exact_args_matches_generic :
    forall s,
      call_cache_sound s ->
      dispatch_call_py_exact_args s = generic_call s.
  Proof.
    intros s Hsound.
    unfold dispatch_call_py_exact_args.
    destruct (guard_call_py_exact_args s) eqn:Hguard.
    - exact (call_py_exact_args_refinement s Hsound Hguard).
    - reflexivity.
  Qed.

  Definition guard_call_bound_method_exact_args (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_self view, view_callable view with
        | VNull, VExactBoundMethod function receiver_payload =>
            negb (pep523_hooked s) &&
            (function_exact function &&
             (Nat.eqb
                (function_version function)
                (cached_function_version s) &&
              (Nat.eqb (function_arity function) (oparg s + 1) &&
               (frame_stack_space s && Nat.ltb 1 (recursion_remaining s)))))
        | _, _ => false
        end
    | None => false
    end.

  Definition bound_method_fast_path_precondition (s : State) : Prop :=
    exists view function receiver_payload,
      decode_call s = Some view /\
      view_self view = VNull /\
      view_callable view = VExactBoundMethod function receiver_payload /\
      pep523_hooked s = false /\
      function_exact function = true /\
      Nat.eqb
        (function_version function) (cached_function_version s) = true /\
      Nat.eqb (function_arity function) (oparg s + 1) = true /\
      frame_stack_space s = true /\
      Nat.ltb 1 (recursion_remaining s) = true.

  Definition specialized_call_bound_method_exact_args (s : State) : Outcome :=
    if guard_call_bound_method_exact_args s then
      match decode_call s with
      | Some view =>
          match view_self view, view_callable view with
          | VNull, VExactBoundMethod function receiver_payload =>
              trusted_exact_args_frame s
                (expand_bound_method_view view function receiver_payload)
                function
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem call_bound_method_exact_args_guard_sufficient :
    forall s,
      guard_call_bound_method_exact_args s = true ->
      bound_method_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_bound_method_exact_args in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_self view) eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [direct_function|function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hexact Hrest].
    apply andb_true_iff in Hrest as [Hversion Hrest].
    apply andb_true_iff in Hrest as [Harity Hrest].
    apply andb_true_iff in Hrest as [Hspace Hrecursion].
    exists view, function, receiver_payload.
    repeat split; assumption.
  Qed.

  Theorem call_bound_method_exact_args_refinement :
    forall s,
      call_cache_sound s ->
      guard_call_bound_method_exact_args s = true ->
      contextual_refinement
        (specialized_call_bound_method_exact_args s)
        (generic_call s).
  Proof.
    intros s Hsound Hguard.
    destruct (call_bound_method_exact_args_guard_sufficient s Hguard)
      as (view & function & receiver_payload & Hdecode & Hself & Hcallable &
          Hpep & Hexact & Hversion & Harity & Hspace & Hrecursion).
    pose proof
      (Hsound view
        (expand_bound_method_view view function receiver_payload)
        function Hdecode ltac:(
          unfold normalize_call_view; rewrite Hcallable, Hself; reflexivity)
        Hversion) as [Hvectorcall Hresult].
    unfold contextual_refinement, specialized_call_bound_method_exact_args.
    rewrite Hguard, Hdecode, Hself, Hcallable.
    unfold generic_call.
    rewrite Hdecode.
    unfold normalize_call_view.
    rewrite Hcallable, Hself.
    unfold trusted_exact_args_frame.
    rewrite Hresult.
    rewrite (recursion_guard_implies_nonzero _ Hrecursion), Hpep,
      Hvectorcall.
    reflexivity.
  Qed.

  Theorem call_bound_method_exact_args_deopt_preservation :
    forall s,
      guard_call_bound_method_exact_args s = false ->
      contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. reflexivity. Qed.

  Definition dispatch_call_bound_method_exact_args (s : State) : Outcome :=
    if guard_call_bound_method_exact_args s
    then specialized_call_bound_method_exact_args s
    else generic_call (deopt s).

  Theorem dispatch_call_bound_method_exact_args_matches_generic :
    forall s,
      call_cache_sound s ->
      dispatch_call_bound_method_exact_args s = generic_call s.
  Proof.
    intros s Hsound.
    unfold dispatch_call_bound_method_exact_args.
    destruct (guard_call_bound_method_exact_args s) eqn:Hguard.
    - exact (call_bound_method_exact_args_refinement s Hsound Hguard).
    - reflexivity.
  Qed.

  (** General Python calls omit the exact-arity and unchecked-stack-space
      guards.  [_PyEvalFramePushAndInit] performs argument/default binding and
      can return an exception; [call_completion] keeps that effect observable. *)
  Definition guard_call_py_general (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_callable view with
        | VExactFunction function =>
            negb (pep523_hooked s) &&
            (Nat.eqb
               (function_version function)
               (cached_function_version s) &&
             Nat.ltb 1 (recursion_remaining s))
        | _ => false
        end
    | None => false
    end.

  Definition py_general_fast_path_precondition (s : State) : Prop :=
    exists view function,
      decode_call s = Some view /\
      view_callable view = VExactFunction function /\
      pep523_hooked s = false /\
      Nat.eqb
        (function_version function) (cached_function_version s) = true /\
      Nat.ltb 1 (recursion_remaining s) = true.

  (** Imaginary specification for [_PyEvalFramePushAndInit], argument/default
      binding, return-offset save, and frame transfer. *)
  Definition trusted_general_frame
      (s : State) (view : call_view) (function : py_function) : Outcome :=
    complete_call s view function (function_frame_completion function).

  Definition specialized_call_py_general (s : State) : Outcome :=
    if guard_call_py_general s then
      match decode_call s with
      | Some view =>
          match view_callable view with
          | VExactFunction function => trusted_general_frame s view function
          | _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem call_py_general_guard_sufficient :
    forall s,
      guard_call_py_general s = true ->
      py_general_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_py_general in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|method_function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hversion Hrecursion].
    exists view, function.
    repeat split; assumption.
  Qed.

  Theorem call_py_general_refinement :
    forall s,
      call_cache_sound s ->
      guard_call_py_general s = true ->
      contextual_refinement
        (specialized_call_py_general s)
        (generic_call s).
  Proof.
    intros s Hsound Hguard.
    destruct (call_py_general_guard_sufficient s Hguard)
      as (view & function & Hdecode & Hcallable & Hpep & Hversion &
          Hrecursion).
    pose proof
      (Hsound view view function Hdecode ltac:(
        unfold normalize_call_view; rewrite Hcallable; reflexivity) Hversion)
      as [Hvectorcall Hcompletion].
    unfold contextual_refinement, specialized_call_py_general.
    rewrite Hguard, Hdecode, Hcallable.
    unfold generic_call.
    rewrite Hdecode.
    unfold normalize_call_view.
    rewrite Hcallable.
    unfold trusted_general_frame.
    rewrite Hcompletion.
    rewrite (recursion_guard_implies_nonzero _ Hrecursion), Hpep,
      Hvectorcall.
    reflexivity.
  Qed.

  Theorem call_py_general_deopt_preservation :
    forall s,
      guard_call_py_general s = false ->
      contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. reflexivity. Qed.

  Definition dispatch_call_py_general (s : State) : Outcome :=
    if guard_call_py_general s
    then specialized_call_py_general s
    else generic_call (deopt s).

  Theorem dispatch_call_py_general_matches_generic :
    forall s,
      call_cache_sound s ->
      dispatch_call_py_general s = generic_call s.
  Proof.
    intros s Hsound.
    unfold dispatch_call_py_general.
    destruct (guard_call_py_general s) eqn:Hguard.
    - exact (call_py_general_refinement s Hsound Hguard).
    - reflexivity.
  Qed.

  Definition guard_call_bound_method_general (s : State) : bool :=
    match decode_call s with
    | Some view =>
        match view_self view, view_callable view with
        | VNull, VExactBoundMethod function receiver_payload =>
            negb (pep523_hooked s) &&
            (function_exact function &&
             (Nat.eqb
                (function_version function)
                (cached_function_version s) &&
              Nat.ltb 1 (recursion_remaining s)))
        | _, _ => false
        end
    | None => false
    end.

  Definition bound_method_general_fast_path_precondition
      (s : State) : Prop :=
    exists view function receiver_payload,
      decode_call s = Some view /\
      view_self view = VNull /\
      view_callable view = VExactBoundMethod function receiver_payload /\
      pep523_hooked s = false /\
      function_exact function = true /\
      Nat.eqb
        (function_version function) (cached_function_version s) = true /\
      Nat.ltb 1 (recursion_remaining s) = true.

  Definition specialized_call_bound_method_general (s : State) : Outcome :=
    if guard_call_bound_method_general s then
      match decode_call s with
      | Some view =>
          match view_self view, view_callable view with
          | VNull, VExactBoundMethod function receiver_payload =>
              trusted_general_frame s
                (expand_bound_method_view view function receiver_payload)
                function
          | _, _ => raise_without_pop s EInternalInvariant
          end
      | None => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem call_bound_method_general_guard_sufficient :
    forall s,
      guard_call_bound_method_general s = true ->
      bound_method_general_fast_path_precondition s.
  Proof.
    intros s Hguard.
    unfold guard_call_bound_method_general in Hguard.
    destruct (decode_call s) as [view|] eqn:Hdecode; try discriminate.
    destruct (view_self view) eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [direct_function|function receiver_payload|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Hpep Hrest].
    apply negb_true_iff in Hpep.
    apply andb_true_iff in Hrest as [Hexact Hrest].
    apply andb_true_iff in Hrest as [Hversion Hrecursion].
    exists view, function, receiver_payload.
    repeat split; assumption.
  Qed.

  Theorem call_bound_method_general_refinement :
    forall s,
      call_cache_sound s ->
      guard_call_bound_method_general s = true ->
      contextual_refinement
        (specialized_call_bound_method_general s)
        (generic_call s).
  Proof.
    intros s Hsound Hguard.
    destruct (call_bound_method_general_guard_sufficient s Hguard)
      as (view & function & receiver_payload & Hdecode & Hself & Hcallable &
          Hpep & Hexact & Hversion & Hrecursion).
    pose proof
      (Hsound view
        (expand_bound_method_view view function receiver_payload)
        function Hdecode ltac:(
          unfold normalize_call_view; rewrite Hcallable, Hself; reflexivity)
        Hversion) as [Hvectorcall Hcompletion].
    unfold contextual_refinement, specialized_call_bound_method_general.
    rewrite Hguard, Hdecode, Hself, Hcallable.
    unfold generic_call.
    rewrite Hdecode.
    unfold normalize_call_view.
    rewrite Hcallable, Hself.
    unfold trusted_general_frame.
    rewrite Hcompletion.
    rewrite (recursion_guard_implies_nonzero _ Hrecursion), Hpep,
      Hvectorcall.
    reflexivity.
  Qed.

  Theorem call_bound_method_general_deopt_preservation :
    forall s,
      guard_call_bound_method_general s = false ->
      contextual_refinement (generic_call (deopt s)) (generic_call s).
  Proof. reflexivity. Qed.

  Definition dispatch_call_bound_method_general (s : State) : Outcome :=
    if guard_call_bound_method_general s
    then specialized_call_bound_method_general s
    else generic_call (deopt s).

  Theorem dispatch_call_bound_method_general_matches_generic :
    forall s,
      call_cache_sound s ->
      dispatch_call_bound_method_general s = generic_call s.
  Proof.
    intros s Hsound.
    unfold dispatch_call_bound_method_general.
    destruct (guard_call_bound_method_general s) eqn:Hguard.
    - exact (call_bound_method_general_refinement s Hsound Hguard).
    - reflexivity.
  Qed.

  Record PythonCallConstruction : Type := {
    captured_function_id : nat;
    captured_function_version : nat;
    captured_function_arity : nat;
    captured_function_result : nat;
    captured_version_nonzero : captured_function_version <> 0;
    captured_exact_python_function : bool;
    captured_exact_python_function_valid :
      captured_exact_python_function = true;
    captured_simple_function : bool;
    captured_simple_function_valid : captured_simple_function = true;
    captured_default_vectorcall : bool;
    captured_default_vectorcall_valid : captured_default_vectorcall = true;
    captured_specialization_enabled : bool;
    captured_specialization_enabled_valid :
      captured_specialization_enabled = true;
  }.

  Definition installed_function
      (construction : PythonCallConstruction) : py_function :=
    {| function_id := captured_function_id construction;
       function_exact := true;
       function_version := captured_function_version construction;
       function_arity := captured_function_arity construction;
       function_generic_completion :=
         CallReturned (captured_function_result construction);
       function_frame_completion :=
         CallReturned (captured_function_result construction);
       function_default_vectorcall := true |}.

  Theorem installed_function_call_contract :
    forall construction,
      function_call_contract (installed_function construction).
  Proof. intros construction; split; reflexivity. Qed.

  Record RuntimeWorld : Type := {
    reachable_function : py_function -> Prop;
  }.

  Definition runtime_call_contract
      (world : RuntimeWorld) (cached_version : nat) : Prop :=
    forall function,
      reachable_function world function ->
      Nat.eqb (function_version function) cached_version = true ->
      function_call_contract function.

  Record CertifiedInput : Type := {
    input_world : RuntimeWorld;
    input_state : State;
    input_callable_reachable :
      forall view normalized_view function,
        decode_call input_state = Some view ->
        normalize_call_view view = Some (normalized_view, function) ->
        reachable_function input_world function;
    input_runtime_contract :
      runtime_call_contract
        input_world (cached_function_version input_state);
  }.

  Theorem input_call_cache_sound :
    forall input,
      call_cache_sound (input_state input).
  Proof.
    intros [world s Hreachable Hcontract]
      view normalized_view function Hdecode Hnormalized Hversion.
    apply (Hcontract function
      (Hreachable view normalized_view function Hdecode Hnormalized)).
    exact Hversion.
  Qed.

  Definition counterexample_function : py_function :=
    {| function_id := 1;
       function_exact := true;
       function_version := 7;
       function_arity := 1;
       function_generic_completion := CallReturned 10;
       function_frame_completion := CallReturned 10;
       function_default_vectorcall := false |}.

  Definition vectorcall_counterexample : State :=
    {| stack :=
         [VArgument 5; VNull; VExactFunction counterexample_function];
       ip := 2;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 7;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Theorem runtime_guards_accept_overridden_vectorcall :
    guard_call_py_exact_args vectorcall_counterexample = true.
  Proof. reflexivity. Qed.

  Theorem overridden_vectorcall_still_satisfies_frame_contract :
    function_frame_contract counterexample_function.
  Proof. reflexivity. Qed.

  (** The frame result agrees, but generic CALL takes the external-vectorcall
      event branch.  Thus the CompCert-derived default-vectorcall/cache fact
      is logically necessary, not merely receipt metadata. *)
  Theorem runtime_guards_alone_are_unsound :
    ~ contextual_refinement
        (specialized_call_py_exact_args vectorcall_counterexample)
        (generic_call vectorcall_counterexample).
  Proof. intros H; discriminate H. Qed.

  Definition binding_error_function : py_function :=
    {| function_id := 2;
       function_exact := true;
       function_version := 9;
       function_arity := 3;
       function_generic_completion := CallRaised ETypeError;
       function_frame_completion := CallRaised ETypeError;
       function_default_vectorcall := true |}.

  Definition binding_error_state : State :=
    {| stack := [VArgument 5; VNull; VExactFunction binding_error_function];
       ip := 4;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 9;
       pep523_hooked := false;
       frame_stack_space := false;
       recursion_remaining := 2 |}.

  Theorem general_binding_error_guarded :
    guard_call_py_general binding_error_state = true.
  Proof. reflexivity. Qed.

  (** The general-frame contract preserves argument-binding failure even
      though the exact-frame stack-space guard is intentionally absent. *)
  Theorem general_binding_error_preserved :
    contextual_refinement
      (specialized_call_py_general binding_error_state)
      (generic_call binding_error_state).
  Proof. reflexivity. Qed.
End CPythonCallPyExactArgs.

Print Assumptions
  CPythonCallPyExactArgs.call_py_exact_args_guard_sufficient.
Print Assumptions CPythonCallPyExactArgs.call_py_exact_args_refinement.
Print Assumptions
  CPythonCallPyExactArgs.call_py_exact_args_deopt_preservation.
Print Assumptions CPythonCallPyExactArgs.installed_function_call_contract.
Print Assumptions CPythonCallPyExactArgs.runtime_guards_alone_are_unsound.
Print Assumptions
  CPythonCallPyExactArgs.overridden_vectorcall_still_satisfies_frame_contract.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_exact_args_guard_sufficient.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_exact_args_refinement.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_exact_args_deopt_preservation.
Print Assumptions CPythonCallPyExactArgs.call_py_general_guard_sufficient.
Print Assumptions CPythonCallPyExactArgs.call_py_general_refinement.
Print Assumptions CPythonCallPyExactArgs.call_py_general_deopt_preservation.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_general_guard_sufficient.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_general_refinement.
Print Assumptions
  CPythonCallPyExactArgs.call_bound_method_general_deopt_preservation.
Print Assumptions CPythonCallPyExactArgs.general_binding_error_preserved.
