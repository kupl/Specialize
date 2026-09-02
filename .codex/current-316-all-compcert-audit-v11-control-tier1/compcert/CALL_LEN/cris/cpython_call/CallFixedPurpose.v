From Stdlib Require Import List Bool Arith.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Outcome semantics for CPython 3.15.0b4's fixed-purpose
    [CALL_BUILTIN_O] and [CALL_LEN] rules.  The former has a variable-width
    CALL layout; the latter's macro reads a physical three-slot layout and
    relies on [specialize_c_call] to establish [oparg = 1]. *)
Module CPythonCallFixedPurpose.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive FixedPurposeKind : Type :=
  | CallBuiltinO
  | CallLen.

  Record FixedPurposeState : Type := {
    fixed_non_py_state : NonPyState;
    fixed_callable_tag : nat;
    fixed_exact_cfunction : bool;
    fixed_meth_o : bool;
    fixed_cfunction_nonnull : bool;
    fixed_recursion_ok : bool;
    fixed_direct_completion : call_completion;
    (** Context facts used only by the guard-selected [CALL_LEN] proof.  The
        length/boxing completion itself is shared with the fast path and is
        justified by the generated Clight receipt; these booleans retain the
        genuinely generic-only route conditions. *)
    fixed_len_cache_adequate : bool;
    fixed_len_generic_recursion_entry : bool;
    fixed_len_result_validation_preserves : bool;
  }.

  Definition fixed_machine_state (input : FixedPurposeState) : State :=
    machine_state (fixed_non_py_state input).

  (** This view follows [_CALL_LEN]'s physical stack declaration rather than
      interpreting [oparg].  It coincides with [decode_call] only once the
      source-derived installation fact [oparg = 1] is supplied. *)
  Definition decode_physical_one_arg (s : State) : option call_view :=
    match stack s with
    | arg :: null :: callable :: rest =>
        Some
          {| view_args := [arg];
             view_self := null;
             view_callable := callable;
             view_rest := rest |}
    | _ => None
    end.

  Lemma decode_physical_one_arg_matches_call :
    forall s,
      oparg s = 1 ->
      decode_physical_one_arg s = decode_call s.
  Proof.
    intros s Harity.
    unfold decode_physical_one_arg, decode_call.
    rewrite Harity.
    destruct (stack s) as [|arg [|self [|callable rest]]]; reflexivity.
  Qed.

  Definition guard_fixed_purpose
      (kind : FixedPurposeKind) (input : FixedPurposeState) : bool :=
    match kind with
    | CallBuiltinO =>
        match decode_call (fixed_machine_state input) with
        | Some view =>
            match view_callable view with
            | VOther tag =>
                Nat.eqb tag (fixed_callable_tag input) &&
                (fixed_exact_cfunction input &&
                 (fixed_meth_o input &&
                  (Nat.eqb
                     (oparg (fixed_machine_state input) +
                      has_self (view_self view)) 1 &&
                   fixed_recursion_ok input)))
            | _ => false
            end
        | None => false
        end
    | CallLen =>
        match decode_physical_one_arg (fixed_machine_state input) with
        | Some view =>
            match view_self view, view_callable view with
            | VNull, VOther tag => Nat.eqb tag (fixed_callable_tag input)
            | _, _ => false
            end
        | None => false
        end
    end.

  Definition fixed_source_precondition
      (kind : FixedPurposeKind) (input : FixedPurposeState) : Prop :=
    match kind with
    | CallBuiltinO => fixed_cfunction_nonnull input = true
    | CallLen => oparg (fixed_machine_state input) = 1
    end.

  Definition fixed_fast_path_precondition
      (kind : FixedPurposeKind) (input : FixedPurposeState) : Prop :=
    match kind with
    | CallBuiltinO =>
        exists view tag,
          decode_call (fixed_machine_state input) = Some view /\
          view_callable view = VOther tag /\
          Nat.eqb tag (fixed_callable_tag input) = true /\
          fixed_exact_cfunction input = true /\
          fixed_meth_o input = true /\
          Nat.eqb
            (oparg (fixed_machine_state input) +
             has_self (view_self view)) 1 = true /\
          fixed_recursion_ok input = true /\
          fixed_cfunction_nonnull input = true
    | CallLen =>
        exists view tag,
          decode_physical_one_arg (fixed_machine_state input) = Some view /\
          view_self view = VNull /\
          view_callable view = VOther tag /\
          Nat.eqb tag (fixed_callable_tag input) = true /\
          oparg (fixed_machine_state input) = 1
    end.

  Definition generic_fixed_call (input : FixedPurposeState) : Outcome :=
    generic_non_py_call (fixed_non_py_state input).

  (** Generic [CALL] restricted by the installed/runtime [len] guard.  It
      shares the opaque length/boxing completion with [_CALL_LEN], rather
      than assuming an equality between two independently supplied results.
      Outside the extracted context it falls back to the unrestricted
      generic completion or exposes the generic-only failures. *)
  Definition fixed_len_generic_completion
      (input : FixedPurposeState) : call_completion :=
    if fixed_len_cache_adequate input then
      if fixed_len_generic_recursion_entry input then
        if fixed_len_result_validation_preserves input then
          fixed_direct_completion input
        else CallRaised EInternalInvariant
      else CallRaised ERecursionError
    else generic_vectorcall_completion (fixed_non_py_state input).

  Definition fixed_len_generic_non_py_state
      (input : FixedPurposeState) : NonPyState :=
    {| machine_state := machine_state (fixed_non_py_state input);
       generic_vectorcall_completion := fixed_len_generic_completion input;
       raw_vectorcall_completion :=
         raw_vectorcall_completion (fixed_non_py_state input);
       periodic_exception := periodic_exception (fixed_non_py_state input) |}.

  Definition generic_fixed_len_call (input : FixedPurposeState) : Outcome :=
    generic_non_py_call (fixed_len_generic_non_py_state input).

  Definition fixed_len_observable_boundary
      (input : FixedPurposeState) : Prop :=
    fixed_len_cache_adequate input = true /\
    fixed_len_generic_recursion_entry input = true /\
    fixed_len_result_validation_preserves input = true /\
    periodic_exception (fixed_non_py_state input) = None.

  (** Direct trampoline/length behavior is related to generic vectorcall by
      an explicit imaginary specification.  [CALL_LEN] omits
      [_CHECK_PERIODIC_AT_END], so the initial signal-free profile is also
      explicit rather than hidden in the proof. *)
  Definition fixed_direct_contract
      (kind : FixedPurposeKind) (input : FixedPurposeState) : Prop :=
    fixed_direct_completion input =
      generic_vectorcall_completion (fixed_non_py_state input) /\
    match kind with
    | CallBuiltinO => True
    | CallLen => periodic_exception (fixed_non_py_state input) = None
    end.

  Definition complete_fixed_direct
      (kind : FixedPurposeKind) (input : FixedPurposeState)
      (view : call_view) : Outcome :=
    let direct :=
      complete_external_call (fixed_machine_state input) view
        (fixed_direct_completion input) in
    match kind with
    | CallBuiltinO =>
        apply_periodic (periodic_exception (fixed_non_py_state input)) direct
    | CallLen => direct
    end.

  Definition specialized_fixed_call
      (kind : FixedPurposeKind) (input : FixedPurposeState) : Outcome :=
    if guard_fixed_purpose kind input then
      match kind with
      | CallBuiltinO =>
          match decode_call (fixed_machine_state input) with
          | Some view => complete_fixed_direct kind input view
          | None =>
              raise_without_pop
                (fixed_machine_state input) EInternalInvariant
          end
      | CallLen =>
          match decode_physical_one_arg (fixed_machine_state input) with
          | Some view => complete_fixed_direct kind input view
          | None =>
              raise_without_pop
                (fixed_machine_state input) EInternalInvariant
          end
      end
    else Deoptimized (fixed_machine_state input).

  Definition deopt_fixed (input : FixedPurposeState) : FixedPurposeState :=
    input.

  Theorem fixed_guard_sufficient :
    forall kind input,
      fixed_source_precondition kind input ->
      guard_fixed_purpose kind input = true ->
      fixed_fast_path_precondition kind input.
  Proof.
    intros kind input Hsource Hguard.
    destruct kind.
    - simpl in Hsource, Hguard |- *.
      destruct (decode_call (fixed_machine_state input)) as [view|]
        eqn:Hdecode; try discriminate.
      destruct (view_callable view) as
        [function|function receiver|argument| |result|tag]
        eqn:Hcallable; try discriminate.
      repeat rewrite andb_true_iff in Hguard.
      destruct Hguard as (Htag & Hexact & Hmeth & Harity & Hrecursion).
      exists view, tag. repeat split; assumption.
    - simpl in Hsource, Hguard |- *.
      destruct (decode_physical_one_arg (fixed_machine_state input))
        as [view|] eqn:Hdecode; try discriminate.
      destruct (view_self view) as
        [function|function receiver|argument| |result|self_tag]
        eqn:Hself; try discriminate.
      destruct (view_callable view) as
        [function|function receiver|argument| |result|tag]
        eqn:Hcallable; try discriminate.
      exists view, tag. repeat split; assumption.
  Qed.

  Theorem fixed_refinement :
    forall kind input,
      fixed_source_precondition kind input ->
      fixed_direct_contract kind input ->
      guard_fixed_purpose kind input = true ->
      contextual_refinement
        (specialized_fixed_call kind input)
        (generic_fixed_call input).
  Proof.
    intros kind input Hsource [Hcompletion Hperiodic] Hguard.
    destruct kind.
    - simpl in Hsource, Hperiodic, Hguard |- *.
      unfold guard_fixed_purpose in Hguard.
      destruct (decode_call (fixed_machine_state input)) as [view|]
        eqn:Hdecode; try discriminate.
      destruct (view_callable view) as
        [function|function receiver|argument| |result|tag]
        eqn:Hcallable; try discriminate.
      unfold specialized_fixed_call, guard_fixed_purpose.
      rewrite Hdecode, Hcallable. simpl in Hguard |- *.
      rewrite Hguard.
      unfold generic_fixed_call, generic_non_py_call.
      unfold fixed_machine_state in Hdecode |- *.
      rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
      unfold complete_fixed_direct. simpl.
      rewrite Hcompletion. reflexivity.
    - simpl in Hsource, Hperiodic, Hguard |- *.
      unfold guard_fixed_purpose in Hguard.
      destruct (decode_physical_one_arg (fixed_machine_state input))
        as [view|] eqn:Hphysical; try discriminate.
      destruct (view_self view) as
        [function|function receiver|argument| |result|self_tag]
        eqn:Hself; try discriminate.
      destruct (view_callable view) as
        [function|function receiver|argument| |result|tag]
        eqn:Hcallable; try discriminate.
      assert (Hdecode : decode_call (fixed_machine_state input) = Some view).
      { rewrite <- (decode_physical_one_arg_matches_call
          (fixed_machine_state input) Hsource). exact Hphysical. }
      unfold specialized_fixed_call, guard_fixed_purpose.
      rewrite Hphysical, Hself, Hcallable. simpl in Hguard |- *.
      rewrite Hguard.
      unfold generic_fixed_call, generic_non_py_call.
      unfold fixed_machine_state in Hdecode |- *.
      rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
      unfold complete_fixed_direct. simpl.
      rewrite Hcompletion, Hperiodic.
      destruct
        (generic_vectorcall_completion (fixed_non_py_state input));
        reflexivity.
  Qed.

  Theorem fixed_len_refinement :
    forall input,
      fixed_source_precondition CallLen input ->
      fixed_len_observable_boundary input ->
      guard_fixed_purpose CallLen input = true ->
      contextual_refinement
        (specialized_fixed_call CallLen input)
        (generic_fixed_len_call input).
  Proof.
    intros input Hsource
      (Hcache & Hrecursion & Hresult & Hperiodic) Hguard.
    simpl in Hsource, Hguard |- *.
    unfold guard_fixed_purpose in Hguard.
    destruct (decode_physical_one_arg (fixed_machine_state input))
      as [view|] eqn:Hphysical; try discriminate.
    destruct (view_self view) as
      [function|function receiver|argument| |result|self_tag]
      eqn:Hself; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    assert (Hdecode : decode_call (fixed_machine_state input) = Some view).
    { rewrite <- (decode_physical_one_arg_matches_call
        (fixed_machine_state input) Hsource). exact Hphysical. }
    unfold specialized_fixed_call, guard_fixed_purpose.
    rewrite Hphysical, Hself, Hcallable. simpl in Hguard |- *.
    rewrite Hguard.
    unfold generic_fixed_len_call, generic_non_py_call,
      fixed_len_generic_non_py_state, fixed_len_generic_completion.
    unfold fixed_machine_state in Hdecode |- *.
    cbn. rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    unfold complete_fixed_direct. simpl.
    rewrite Hcache, Hrecursion, Hresult, Hperiodic.
    destruct (fixed_direct_completion input); reflexivity.
  Qed.

  (** Preserve the checked Clight relations alongside the parametric Outcome
      refinement.  The provider and boxer stay opaque, but deleting either
      source receipt now changes the returned proof object's type instead of
      leaving an unused premise. *)
  Record FixedLenSourceCheckedRefinement
      (length_boxing_source_agreement : Prop)
      (admissible_residual_source_agreement : Prop)
      (input : FixedPurposeState) : Prop := {
    fixed_len_checked_length_boxing_source :
      length_boxing_source_agreement;
    fixed_len_checked_admissible_residual_source :
      admissible_residual_source_agreement;
    fixed_len_checked_outcome_refinement :
      contextual_refinement
        (specialized_fixed_call CallLen input)
        (generic_fixed_len_call input);
  }.

  Theorem fixed_len_refinement_with_clight_receipt :
    forall (length_boxing_source_agreement : Prop)
      (admissible_residual_source_agreement : Prop),
      length_boxing_source_agreement ->
      admissible_residual_source_agreement ->
      forall input,
        fixed_source_precondition CallLen input ->
        fixed_len_observable_boundary input ->
        guard_fixed_purpose CallLen input = true ->
        FixedLenSourceCheckedRefinement
          length_boxing_source_agreement
          admissible_residual_source_agreement input.
  Proof.
    intros length_boxing_source_agreement
      admissible_residual_source_agreement Hlength Hresidual input
      Hsource Hboundary Hguard.
    constructor.
    - exact Hlength.
    - exact Hresidual.
    - exact (fixed_len_refinement
        input Hsource Hboundary Hguard).
  Qed.

  Theorem fixed_deopt_preservation :
    forall kind input,
      guard_fixed_purpose kind input = false ->
      contextual_refinement
        (generic_fixed_call (deopt_fixed input))
        (generic_fixed_call input).
  Proof. reflexivity. Qed.

  Definition dispatch_fixed
      (kind : FixedPurposeKind) (input : FixedPurposeState) : Outcome :=
    if guard_fixed_purpose kind input
    then specialized_fixed_call kind input
    else generic_fixed_call (deopt_fixed input).

  Definition dispatch_fixed_len (input : FixedPurposeState) : Outcome :=
    if guard_fixed_purpose CallLen input
    then specialized_fixed_call CallLen input
    else generic_fixed_len_call (deopt_fixed input).

  Theorem dispatch_fixed_len_matches_generic :
    forall input,
      fixed_source_precondition CallLen input ->
      fixed_len_observable_boundary input ->
      dispatch_fixed_len input = generic_fixed_len_call input.
  Proof.
    intros input Hsource Hboundary.
    unfold dispatch_fixed_len.
    destruct (guard_fixed_purpose CallLen input) eqn:Hguard.
    - exact (fixed_len_refinement input Hsource Hboundary Hguard).
    - reflexivity.
  Qed.

  Theorem dispatch_fixed_matches_generic :
    forall kind input,
      fixed_source_precondition kind input ->
      fixed_direct_contract kind input ->
      dispatch_fixed kind input = generic_fixed_call input.
  Proof.
    intros kind input Hsource Hcontract.
    unfold dispatch_fixed.
    destruct (guard_fixed_purpose kind input) eqn:Hguard.
    - exact (fixed_refinement kind input Hsource Hcontract Hguard).
    - reflexivity.
  Qed.

  Definition fixed_counterexample_state : State :=
    {| stack := [VArgument 4; VNull; VOther 7];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition missing_cfunction_state : FixedPurposeState :=
    {| fixed_non_py_state :=
         {| machine_state := fixed_counterexample_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       fixed_callable_tag := 7;
       fixed_exact_cfunction := true;
       fixed_meth_o := true;
       fixed_cfunction_nonnull := false;
       fixed_recursion_ok := true;
       fixed_direct_completion := CallReturned 10;
       fixed_len_cache_adequate := true;
       fixed_len_generic_recursion_entry := true;
       fixed_len_result_validation_preserves := true |}.

  Theorem builtin_o_runtime_guard_misses_function_nonnull :
    guard_fixed_purpose CallBuiltinO missing_cfunction_state = true /\
    ~ fixed_fast_path_precondition CallBuiltinO missing_cfunction_state.
  Proof.
    split; [reflexivity|].
    intros (view & tag & Hdecode & Hcallable & Htag & Hexact & Hmeth &
      Harity & Hrecursion & Hnonnull).
    discriminate Hnonnull.
  Qed.

  Definition missing_len_arity_state : FixedPurposeState :=
    {| fixed_non_py_state :=
         {| machine_state :=
              {| stack := [VArgument 4; VNull; VOther 7];
                 ip := 3;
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
       fixed_callable_tag := 7;
       fixed_exact_cfunction := true;
       fixed_meth_o := true;
       fixed_cfunction_nonnull := true;
       fixed_recursion_ok := true;
       fixed_direct_completion := CallReturned 10;
       fixed_len_cache_adequate := true;
       fixed_len_generic_recursion_entry := true;
       fixed_len_result_validation_preserves := true |}.

  Theorem len_runtime_guard_misses_installed_arity :
    guard_fixed_purpose CallLen missing_len_arity_state = true /\
    ~ fixed_fast_path_precondition CallLen missing_len_arity_state.
  Proof.
    split; [reflexivity|].
    intros (view & tag & Hdecode & Hself & Hcallable & Htag & Harity).
    discriminate Harity.
  Qed.
End CPythonCallFixedPurpose.

Print Assumptions CPythonCallFixedPurpose.fixed_guard_sufficient.
Print Assumptions CPythonCallFixedPurpose.fixed_refinement.
Print Assumptions CPythonCallFixedPurpose.fixed_len_refinement.
Print Assumptions
  CPythonCallFixedPurpose.fixed_len_refinement_with_clight_receipt.
Print Assumptions CPythonCallFixedPurpose.fixed_deopt_preservation.
Print Assumptions CPythonCallFixedPurpose.dispatch_fixed_matches_generic.
Print Assumptions
  CPythonCallFixedPurpose.dispatch_fixed_len_matches_generic.
Print Assumptions
  CPythonCallFixedPurpose.builtin_o_runtime_guard_misses_function_nonnull.
Print Assumptions
  CPythonCallFixedPurpose.len_runtime_guard_misses_installed_arity.
