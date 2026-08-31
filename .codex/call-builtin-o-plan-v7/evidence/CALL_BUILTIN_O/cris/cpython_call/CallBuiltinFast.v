From Stdlib Require Import List Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Shared Outcome semantics for CPython's exact builtin C-function
    specializations, including FASTCALL, FASTCALL-with-keywords, and METH_O.
    Opaque
    [VOther] values denote extension callables; the surrounding snapshot
    records the exact-C-function and calling-convention facts read by the
    extracted guards. *)
Module CPythonCallBuiltinFast.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive BuiltinConvention : Type :=
  | MethFastcall
  | MethFastcallKeywords
  | MethO
  | MethOther.

  Inductive BuiltinKind : Type :=
  | BuiltinFast
  | BuiltinFastWithKeywords
  | BuiltinO.

  Definition convention_eqb
      (lhs rhs : BuiltinConvention) : bool :=
    match lhs, rhs with
    | MethFastcall, MethFastcall
    | MethFastcallKeywords, MethFastcallKeywords
    | MethO, MethO
    | MethOther, MethOther => true
    | _, _ => false
    end.

  Definition expected_convention (kind : BuiltinKind) : BuiltinConvention :=
    match kind with
    | BuiltinFast => MethFastcall
    | BuiltinFastWithKeywords => MethFastcallKeywords
    | BuiltinO => MethO
    end.

  Record BuiltinState : Type := {
    builtin_non_py_state : NonPyState;
    builtin_callable_tag : nat;
    builtin_exact_cfunction : bool;
    builtin_convention : BuiltinConvention;
    (** Result of the opaque native C entry point.  The generated CompCert
        receipt proves that fast and guard-selected generic source expose the
        same entry point and payload, so this is shared rather than duplicated
        as unrelated fast/generic completions. *)
    (** Opaque native behavior indexed by the calling convention carried in
        the payload.  Under the extracted guard the specialized convention
        and generic selector convention coincide; outside that domain they
        may observably differ, which keeps guard-mutation counterexamples
        meaningful without assuming a handwritten helper equality. *)
    builtin_native_completion : BuiltinConvention -> call_completion;
    (** Observable effects present only around generic vectorcall. *)
    builtin_generic_recursion_entry : bool;
    builtin_result_validation_preserves : bool;
  }.

  Definition builtin_machine_state (input : BuiltinState) : State :=
    machine_state (builtin_non_py_state input).

  Definition guard_builtin (kind : BuiltinKind) (input : BuiltinState) : bool :=
    match decode_call (builtin_machine_state input) with
    | Some view =>
        match view_callable view with
        | VOther tag =>
            Nat.eqb tag (builtin_callable_tag input) &&
            (builtin_exact_cfunction input &&
             convention_eqb
               (builtin_convention input) (expected_convention kind))
        | _ => false
        end
    | None => false
    end.

  Definition builtin_fast_path_precondition
      (kind : BuiltinKind) (input : BuiltinState) : Prop :=
    exists view tag,
      decode_call (builtin_machine_state input) = Some view /\
      view_callable view = VOther tag /\
      Nat.eqb tag (builtin_callable_tag input) = true /\
      builtin_exact_cfunction input = true /\
      convention_eqb
        (builtin_convention input) (expected_convention kind) = true.

  Definition builtin_generic_completion
      (input : BuiltinState) : call_completion :=
    if builtin_generic_recursion_entry input then
      if builtin_result_validation_preserves input then
        builtin_native_completion input (builtin_convention input)
      else CallRaised EInternalInvariant
    else CallRaised ERecursionError.

  Definition builtin_generic_non_py_state
      (input : BuiltinState) : NonPyState :=
    {| machine_state := machine_state (builtin_non_py_state input);
       generic_vectorcall_completion := builtin_generic_completion input;
       raw_vectorcall_completion :=
         raw_vectorcall_completion (builtin_non_py_state input);
       periodic_exception := periodic_exception (builtin_non_py_state input) |}.

  Definition generic_builtin_call (input : BuiltinState) : Outcome :=
    generic_non_py_call (builtin_generic_non_py_state input).

  (** These are not helper meanings.  They are exactly the two observable
      effects that source extraction finds only on generic vectorcall. *)
  Definition builtin_observable_boundary (input : BuiltinState) : Prop :=
    builtin_generic_recursion_entry input = true /\
    builtin_result_validation_preserves input = true.

  Definition specialized_builtin
      (kind : BuiltinKind) (input : BuiltinState) : Outcome :=
    if guard_builtin kind input then
      match decode_call (builtin_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (builtin_non_py_state input))
            (complete_external_call (builtin_machine_state input) view
              (builtin_native_completion input (expected_convention kind)))
      | None =>
          raise_without_pop (builtin_machine_state input) EInternalInvariant
      end
    else Deoptimized (builtin_machine_state input).

  Definition deopt_builtin (input : BuiltinState) : BuiltinState := input.

  Theorem builtin_guard_sufficient :
    forall kind input,
      guard_builtin kind input = true ->
      builtin_fast_path_precondition kind input.
  Proof.
    intros kind input Hguard.
    unfold guard_builtin in Hguard.
    destruct (decode_call (builtin_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|tag]
      eqn:Hcallable; try discriminate.
    apply andb_true_iff in Hguard as [Htag Hrest].
    apply andb_true_iff in Hrest as [Hexact Hconvention].
    exists view, tag. repeat split; assumption.
  Qed.

  Lemma convention_eqb_true :
    forall lhs rhs,
      convention_eqb lhs rhs = true -> lhs = rhs.
  Proof.
    intros [] [] Heq; try reflexivity; discriminate.
  Qed.

  Theorem builtin_refinement :
    forall kind input,
      builtin_observable_boundary input ->
      guard_builtin kind input = true ->
      contextual_refinement
        (specialized_builtin kind input)
        (generic_builtin_call input).
  Proof.
    intros kind input [Hrecursion Hresult] Hguard.
    destruct (builtin_guard_sufficient kind input Hguard)
      as (view & tag & Hdecode & Hcallable & Htag & Hexact & Hconvention).
    unfold contextual_refinement, specialized_builtin.
    rewrite Hguard.
    unfold builtin_machine_state in Hdecode |- *.
    rewrite Hdecode.
    unfold generic_builtin_call, generic_non_py_call,
      builtin_generic_non_py_state.
    cbn.
    rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    simpl. unfold builtin_generic_completion.
    rewrite Hrecursion, Hresult.
    apply convention_eqb_true in Hconvention.
    rewrite Hconvention. reflexivity.
  Qed.

  (** The high-level model applies the same periodic suffix on both sides.
      A generated source proof must additionally carry a Clight receipt that
      the two source macros really end in the same observable C action.  The
      receipt is intentionally abstract here: its concrete CompCert theorem
      is supplied by the generated specialization module. *)
  Theorem builtin_refinement_with_periodic_receipt :
    forall (native_payload_source_agreement : Prop)
      (periodic_source_agreement : Prop)
      (admissible_residual_source_agreement : Prop),
      native_payload_source_agreement ->
      periodic_source_agreement ->
      admissible_residual_source_agreement ->
      forall kind input,
        builtin_observable_boundary input ->
        guard_builtin kind input = true ->
        contextual_refinement
          (specialized_builtin kind input)
          (generic_builtin_call input).
  Proof.
    intros native_payload_source_agreement periodic_source_agreement
      admissible_residual_source_agreement
      Hpayload Hperiodic Hresidual kind input Hboundary Hguard.
    exact (builtin_refinement kind input Hboundary Hguard).
  Qed.

  Theorem builtin_deopt_preservation :
    forall kind input,
      guard_builtin kind input = false ->
      contextual_refinement
        (generic_builtin_call (deopt_builtin input))
        (generic_builtin_call input).
  Proof. reflexivity. Qed.

  Definition dispatch_builtin
      (kind : BuiltinKind) (input : BuiltinState) : Outcome :=
    if guard_builtin kind input
    then specialized_builtin kind input
    else generic_builtin_call (deopt_builtin input).

  Theorem dispatch_builtin_matches_generic :
    forall kind input,
      builtin_observable_boundary input ->
      dispatch_builtin kind input = generic_builtin_call input.
  Proof.
    intros kind input Hboundary.
    unfold dispatch_builtin.
    destruct (guard_builtin kind input) eqn:Hguard.
    - exact (builtin_refinement kind input Hboundary Hguard).
    - reflexivity.
  Qed.

  Definition builtin_counterexample_state : State :=
    {| stack := [VArgument 4; VNull; VOther 7];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition builtin_recursion_counterexample : BuiltinState :=
    {| builtin_non_py_state :=
         {| machine_state := builtin_counterexample_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       builtin_callable_tag := 7;
       builtin_exact_cfunction := true;
       builtin_convention := MethFastcall;
       builtin_native_completion := fun _ => CallReturned 20;
       builtin_generic_recursion_entry := false;
       builtin_result_validation_preserves := true |}.

  Theorem builtin_runtime_guards_alone_are_unsound :
    guard_builtin BuiltinFast builtin_recursion_counterexample = true /\
    ~ contextual_refinement
        (specialized_builtin BuiltinFast builtin_recursion_counterexample)
        (generic_builtin_call builtin_recursion_counterexample).
  Proof. split; [reflexivity|intros H; discriminate H]. Qed.
End CPythonCallBuiltinFast.

Print Assumptions CPythonCallBuiltinFast.builtin_guard_sufficient.
Print Assumptions CPythonCallBuiltinFast.builtin_refinement.
Print Assumptions
  CPythonCallBuiltinFast.builtin_refinement_with_periodic_receipt.
Print Assumptions CPythonCallBuiltinFast.builtin_deopt_preservation.
Print Assumptions CPythonCallBuiltinFast.dispatch_builtin_matches_generic.
Print Assumptions
  CPythonCallBuiltinFast.builtin_runtime_guards_alone_are_unsound.
