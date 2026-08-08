From Stdlib Require Import List Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Shared Outcome semantics for CPython 3.15.0b4's
    [CALL_BUILTIN_FAST] and [CALL_BUILTIN_FAST_WITH_KEYWORDS].  Opaque
    [VOther] values denote extension callables; the surrounding snapshot
    records the exact-C-function and calling-convention facts read by the
    extracted guards. *)
Module CPythonCallBuiltinFast.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive BuiltinConvention : Type :=
  | MethFastcall
  | MethFastcallKeywords
  | MethOther.

  Inductive BuiltinKind : Type :=
  | BuiltinFast
  | BuiltinFastWithKeywords.

  Definition convention_eqb
      (lhs rhs : BuiltinConvention) : bool :=
    match lhs, rhs with
    | MethFastcall, MethFastcall
    | MethFastcallKeywords, MethFastcallKeywords
    | MethOther, MethOther => true
    | _, _ => false
    end.

  Definition expected_convention (kind : BuiltinKind) : BuiltinConvention :=
    match kind with
    | BuiltinFast => MethFastcall
    | BuiltinFastWithKeywords => MethFastcallKeywords
    end.

  Record BuiltinState : Type := {
    builtin_non_py_state : NonPyState;
    builtin_callable_tag : nat;
    builtin_exact_cfunction : bool;
    builtin_convention : BuiltinConvention;
    builtin_direct_completion : call_completion;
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

  Definition generic_builtin_call (input : BuiltinState) : Outcome :=
    generic_non_py_call (builtin_non_py_state input).

  (** Imaginary contract for the direct [_Py_BuiltinCallFast*_StackRef]
      helper versus generic vectorcall of the same exact C function. *)
  Definition builtin_direct_contract (input : BuiltinState) : Prop :=
    builtin_direct_completion input =
      generic_vectorcall_completion (builtin_non_py_state input).

  Definition specialized_builtin
      (kind : BuiltinKind) (input : BuiltinState) : Outcome :=
    if guard_builtin kind input then
      match decode_call (builtin_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (builtin_non_py_state input))
            (complete_external_call (builtin_machine_state input) view
              (builtin_direct_completion input))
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

  Theorem builtin_refinement :
    forall kind input,
      builtin_direct_contract input ->
      guard_builtin kind input = true ->
      contextual_refinement
        (specialized_builtin kind input)
        (generic_builtin_call input).
  Proof.
    intros kind input Hcontract Hguard.
    destruct (builtin_guard_sufficient kind input Hguard)
      as (view & tag & Hdecode & Hcallable & Htag & Hexact & Hconvention).
    unfold contextual_refinement, specialized_builtin.
    rewrite Hguard.
    unfold builtin_machine_state in Hdecode |- *.
    rewrite Hdecode.
    unfold generic_builtin_call, generic_non_py_call.
    rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    simpl. rewrite Hcontract. reflexivity.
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
      builtin_direct_contract input ->
      dispatch_builtin kind input = generic_builtin_call input.
  Proof.
    intros kind input Hcontract.
    unfold dispatch_builtin.
    destruct (guard_builtin kind input) eqn:Hguard.
    - exact (builtin_refinement kind input Hcontract Hguard).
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

  Definition builtin_contract_counterexample : BuiltinState :=
    {| builtin_non_py_state :=
         {| machine_state := builtin_counterexample_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       builtin_callable_tag := 7;
       builtin_exact_cfunction := true;
       builtin_convention := MethFastcall;
       builtin_direct_completion := CallReturned 20 |}.

  Theorem builtin_runtime_guards_alone_are_unsound :
    guard_builtin BuiltinFast builtin_contract_counterexample = true /\
    ~ contextual_refinement
        (specialized_builtin BuiltinFast builtin_contract_counterexample)
        (generic_builtin_call builtin_contract_counterexample).
  Proof. split; [reflexivity|intros H; discriminate H]. Qed.
End CPythonCallBuiltinFast.

Print Assumptions CPythonCallBuiltinFast.builtin_guard_sufficient.
Print Assumptions CPythonCallBuiltinFast.builtin_refinement.
Print Assumptions CPythonCallBuiltinFast.builtin_deopt_preservation.
Print Assumptions CPythonCallBuiltinFast.dispatch_builtin_matches_generic.
Print Assumptions
  CPythonCallBuiltinFast.builtin_runtime_guards_alone_are_unsound.
