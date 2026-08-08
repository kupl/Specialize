From Stdlib Require Import List Bool.
From CRIS.cpython_call Require Import
  CallPyExactArgs CallNonPyGeneral.

Import ListNotations.

(** Shared Outcome semantics for CPython 3.15.0b4's four direct
    method-descriptor CALL specializations.  [VOther] tags identify the
    descriptor and receiver objects whose exact runtime types are read by
    the extracted guards. *)
Module CPythonCallMethodDescriptor.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Inductive MethodDescriptorConvention : Type :=
  | DescriptorFastcall
  | DescriptorFastcallKeywords
  | DescriptorNoArgs
  | DescriptorOneArg
  | DescriptorOther.

  Inductive MethodDescriptorKind : Type :=
  | MethodDescriptorFast
  | MethodDescriptorFastWithKeywords
  | MethodDescriptorNoArgs
  | MethodDescriptorO.

  Definition descriptor_convention_eqb
      (lhs rhs : MethodDescriptorConvention) : bool :=
    match lhs, rhs with
    | DescriptorFastcall, DescriptorFastcall
    | DescriptorFastcallKeywords, DescriptorFastcallKeywords
    | DescriptorNoArgs, DescriptorNoArgs
    | DescriptorOneArg, DescriptorOneArg
    | DescriptorOther, DescriptorOther => true
    | _, _ => false
    end.

  Definition expected_descriptor_convention
      (kind : MethodDescriptorKind) : MethodDescriptorConvention :=
    match kind with
    | MethodDescriptorFast => DescriptorFastcall
    | MethodDescriptorFastWithKeywords => DescriptorFastcallKeywords
    | MethodDescriptorNoArgs => DescriptorNoArgs
    | MethodDescriptorO => DescriptorOneArg
    end.

  Definition descriptor_requires_recursion_guard
      (kind : MethodDescriptorKind) : bool :=
    match kind with
    | MethodDescriptorNoArgs | MethodDescriptorO => true
    | _ => false
    end.

  Definition effective_arguments (view : call_view) : list value :=
    match view_self view with
    | VNull => view_args view
    | self => self :: view_args view
    end.

  Definition descriptor_arity_guard
      (kind : MethodDescriptorKind) (total_args : nat) : bool :=
    match kind with
    | MethodDescriptorFast | MethodDescriptorFastWithKeywords =>
        negb (Nat.eqb total_args 0)
    | MethodDescriptorNoArgs => Nat.eqb total_args 1
    | MethodDescriptorO => Nat.eqb total_args 2
    end.

  Record MethodDescriptorState : Type := {
    descriptor_non_py_state : NonPyState;
    descriptor_callable_tag : nat;
    descriptor_exact_type : bool;
    descriptor_convention : MethodDescriptorConvention;
    descriptor_receiver_tag : nat;
    descriptor_receiver_exact_type : bool;
    (** Generic method-descriptor binding accepts instances of the declaring
        type and its subtypes.  The specialized guard currently requires
        exact identity; this separate bit lets RQ2 state and prove the
        strictly more general subtype-compatible guard. *)
    descriptor_receiver_compatible_type : bool;
    descriptor_recursion_ok : bool;
    descriptor_direct_completion : call_completion;
  }.

  Definition descriptor_machine_state
      (input : MethodDescriptorState) : State :=
    machine_state (descriptor_non_py_state input).

  Definition descriptor_guard
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : bool :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match view_callable view, effective_arguments view with
        | VOther callable_tag, VOther receiver_tag :: _ =>
            Nat.eqb callable_tag (descriptor_callable_tag input) &&
            (descriptor_exact_type input &&
             (descriptor_convention_eqb
                (descriptor_convention input)
                (expected_descriptor_convention kind) &&
              (descriptor_arity_guard kind
                 (oparg (descriptor_machine_state input) +
                  has_self (view_self view)) &&
               (Nat.eqb receiver_tag (descriptor_receiver_tag input) &&
                (descriptor_receiver_exact_type input &&
                 (if descriptor_requires_recursion_guard kind
                  then descriptor_recursion_ok input
                  else true))))))
        | _, _ => false
        end
    | None => false
    end.

  Definition descriptor_fast_path_precondition
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : Prop :=
    exists view callable_tag receiver_tag receiver_args,
      decode_call (descriptor_machine_state input) = Some view /\
      view_callable view = VOther callable_tag /\
      effective_arguments view = VOther receiver_tag :: receiver_args /\
      Nat.eqb callable_tag (descriptor_callable_tag input) = true /\
      descriptor_exact_type input = true /\
      descriptor_convention_eqb
        (descriptor_convention input)
        (expected_descriptor_convention kind) = true /\
      descriptor_arity_guard kind
        (oparg (descriptor_machine_state input) +
         has_self (view_self view)) = true /\
      Nat.eqb receiver_tag (descriptor_receiver_tag input) = true /\
      descriptor_receiver_exact_type input = true /\
      (if descriptor_requires_recursion_guard kind
       then descriptor_recursion_ok input
       else true) = true.

  Definition generic_method_descriptor_call
      (input : MethodDescriptorState) : Outcome :=
    generic_non_py_call (descriptor_non_py_state input).

  (** Imaginary contract for the direct method-descriptor helper or
      trampoline call versus generic vectorcall of the same descriptor. *)
  Definition method_descriptor_direct_contract
      (input : MethodDescriptorState) : Prop :=
    descriptor_direct_completion input =
      generic_vectorcall_completion (descriptor_non_py_state input).

  Definition descriptor_receiver_subtype_guard
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : bool :=
    match decode_call (descriptor_machine_state input) with
    | Some view =>
        match view_callable view, effective_arguments view with
        | VOther callable_tag, VOther receiver_tag :: _ =>
            Nat.eqb callable_tag (descriptor_callable_tag input) &&
            (descriptor_exact_type input &&
             (descriptor_convention_eqb
                (descriptor_convention input)
                (expected_descriptor_convention kind) &&
              (descriptor_arity_guard kind
                 (oparg (descriptor_machine_state input) +
                  has_self (view_self view)) &&
               (Nat.eqb receiver_tag (descriptor_receiver_tag input) &&
                (descriptor_receiver_compatible_type input &&
                 (if descriptor_requires_recursion_guard kind
                  then descriptor_recursion_ok input
                  else true))))))
        | _, _ => false
        end
    | None => false
    end.

  Definition descriptor_receiver_subtype_fast_path_precondition
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : Prop :=
    exists view callable_tag receiver_tag receiver_args,
      decode_call (descriptor_machine_state input) = Some view /\
      view_callable view = VOther callable_tag /\
      effective_arguments view = VOther receiver_tag :: receiver_args /\
      Nat.eqb callable_tag (descriptor_callable_tag input) = true /\
      descriptor_exact_type input = true /\
      descriptor_convention_eqb
        (descriptor_convention input)
        (expected_descriptor_convention kind) = true /\
      descriptor_arity_guard kind
        (oparg (descriptor_machine_state input) +
         has_self (view_self view)) = true /\
      Nat.eqb receiver_tag (descriptor_receiver_tag input) = true /\
      descriptor_receiver_compatible_type input = true /\
      (if descriptor_requires_recursion_guard kind
       then descriptor_recursion_ok input
       else true) = true.

  Definition specialized_method_descriptor_receiver_subtype
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : Outcome :=
    if descriptor_receiver_subtype_guard kind input then
      match decode_call (descriptor_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (descriptor_non_py_state input))
            (complete_external_call (descriptor_machine_state input) view
              (descriptor_direct_completion input))
      | None =>
          raise_without_pop (descriptor_machine_state input) EInternalInvariant
      end
    else Deoptimized (descriptor_machine_state input).

  Definition specialized_method_descriptor
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : Outcome :=
    if descriptor_guard kind input then
      match decode_call (descriptor_machine_state input) with
      | Some view =>
          apply_periodic
            (periodic_exception (descriptor_non_py_state input))
            (complete_external_call (descriptor_machine_state input) view
              (descriptor_direct_completion input))
      | None =>
          raise_without_pop (descriptor_machine_state input) EInternalInvariant
      end
    else Deoptimized (descriptor_machine_state input).

  Definition deopt_method_descriptor
      (input : MethodDescriptorState) : MethodDescriptorState := input.

  Theorem method_descriptor_guard_sufficient :
    forall kind input,
      descriptor_guard kind input = true ->
      descriptor_fast_path_precondition kind input.
  Proof.
    intros kind input Hguard.
    unfold descriptor_guard in Hguard.
    destruct (decode_call (descriptor_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|callable_tag]
      eqn:Hcallable; try discriminate.
    destruct (effective_arguments view) as [|receiver rest]
      eqn:Hargs; try discriminate.
    destruct receiver as
      [function|function bound_receiver|argument| |result|receiver_tag]
      eqn:Hreceiver; try discriminate.
    repeat rewrite andb_true_iff in Hguard.
    destruct Hguard as
      (Htag & Hexact & Hconvention & Harity & Hreceiver_tag &
       Hreceiver_exact & Hrecursion).
    exists view, callable_tag, receiver_tag, rest.
    repeat split; assumption.
  Qed.

  Theorem descriptor_receiver_subtype_guard_sufficient :
    forall kind input,
      descriptor_receiver_subtype_guard kind input = true ->
      descriptor_receiver_subtype_fast_path_precondition kind input.
  Proof.
    intros kind input Hguard.
    unfold descriptor_receiver_subtype_guard in Hguard.
    destruct (decode_call (descriptor_machine_state input)) as [view|]
      eqn:Hdecode; try discriminate.
    destruct (view_callable view) as
      [function|function receiver|argument| |result|callable_tag]
      eqn:Hcallable; try discriminate.
    destruct (effective_arguments view) as [|receiver rest]
      eqn:Hargs; try discriminate.
    destruct receiver as
      [function|function bound_receiver|argument| |result|receiver_tag]
      eqn:Hreceiver; try discriminate.
    repeat rewrite andb_true_iff in Hguard.
    destruct Hguard as
      (Htag & Hexact & Hconvention & Harity & Hreceiver_tag &
       Hreceiver_compatible & Hrecursion).
    exists view, callable_tag, receiver_tag, rest.
    repeat split; assumption.
  Qed.

  Theorem method_descriptor_refinement :
    forall kind input,
      method_descriptor_direct_contract input ->
      descriptor_guard kind input = true ->
      contextual_refinement
        (specialized_method_descriptor kind input)
        (generic_method_descriptor_call input).
  Proof.
    intros kind input Hcontract Hguard.
    destruct (method_descriptor_guard_sufficient kind input Hguard)
      as (view & callable_tag & receiver_tag & receiver_args & Hdecode &
          Hcallable & Hargs & Htag & Hexact & Hconvention & Harity &
          Hreceiver_tag & Hreceiver_exact & Hrecursion).
    unfold contextual_refinement, specialized_method_descriptor.
    rewrite Hguard.
    unfold descriptor_machine_state in Hdecode |- *.
    rewrite Hdecode.
    unfold generic_method_descriptor_call, generic_non_py_call.
    rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    simpl. rewrite Hcontract. reflexivity.
  Qed.

  Theorem descriptor_receiver_subtype_refinement :
    forall kind input,
      method_descriptor_direct_contract input ->
      descriptor_receiver_subtype_guard kind input = true ->
      contextual_refinement
        (specialized_method_descriptor_receiver_subtype kind input)
        (generic_method_descriptor_call input).
  Proof.
    intros kind input Hcontract Hguard.
    destruct (descriptor_receiver_subtype_guard_sufficient kind input Hguard)
      as (view & callable_tag & receiver_tag & receiver_args & Hdecode &
          Hcallable & Hargs & Htag & Hexact & Hconvention & Harity &
          Hreceiver_tag & Hreceiver_compatible & Hrecursion).
    unfold contextual_refinement,
      specialized_method_descriptor_receiver_subtype.
    rewrite Hguard.
    unfold descriptor_machine_state in Hdecode |- *.
    rewrite Hdecode.
    unfold generic_method_descriptor_call, generic_non_py_call.
    rewrite Hdecode. unfold normalize_call_view. rewrite Hcallable.
    simpl. rewrite Hcontract. reflexivity.
  Qed.

  Theorem method_descriptor_deopt_preservation :
    forall kind input,
      descriptor_guard kind input = false ->
      contextual_refinement
        (generic_method_descriptor_call (deopt_method_descriptor input))
        (generic_method_descriptor_call input).
  Proof. reflexivity. Qed.

  Definition dispatch_method_descriptor
      (kind : MethodDescriptorKind) (input : MethodDescriptorState) : Outcome :=
    if descriptor_guard kind input
    then specialized_method_descriptor kind input
    else generic_method_descriptor_call (deopt_method_descriptor input).

  Theorem dispatch_method_descriptor_matches_generic :
    forall kind input,
      method_descriptor_direct_contract input ->
      dispatch_method_descriptor kind input =
        generic_method_descriptor_call input.
  Proof.
    intros kind input Hcontract.
    unfold dispatch_method_descriptor.
    destruct (descriptor_guard kind input) eqn:Hguard.
    - exact (method_descriptor_refinement kind input Hcontract Hguard).
    - reflexivity.
  Qed.

  Definition descriptor_counterexample_state : State :=
    {| stack := [VOther 8; VNull; VOther 7];
       ip := 3;
       exc := None;
       events := [];
       oparg := 1;
       cached_function_version := 0;
       pep523_hooked := false;
       frame_stack_space := true;
       recursion_remaining := 2 |}.

  Definition descriptor_contract_counterexample : MethodDescriptorState :=
    {| descriptor_non_py_state :=
         {| machine_state := descriptor_counterexample_state;
            generic_vectorcall_completion := CallReturned 10;
            raw_vectorcall_completion := CallReturned 10;
            periodic_exception := None |};
       descriptor_callable_tag := 7;
       descriptor_exact_type := true;
       descriptor_convention := DescriptorFastcall;
       descriptor_receiver_tag := 8;
       descriptor_receiver_exact_type := true;
       descriptor_receiver_compatible_type := true;
       descriptor_recursion_ok := true;
       descriptor_direct_completion := CallReturned 20 |}.

  Theorem method_descriptor_runtime_guards_alone_are_unsound :
    descriptor_guard MethodDescriptorFast
      descriptor_contract_counterexample = true /\
    ~ contextual_refinement
        (specialized_method_descriptor MethodDescriptorFast
          descriptor_contract_counterexample)
        (generic_method_descriptor_call descriptor_contract_counterexample).
  Proof. split; [reflexivity|intros H; discriminate H]. Qed.
End CPythonCallMethodDescriptor.

Print Assumptions
  CPythonCallMethodDescriptor.method_descriptor_guard_sufficient.
Print Assumptions CPythonCallMethodDescriptor.method_descriptor_refinement.
Print Assumptions
  CPythonCallMethodDescriptor.method_descriptor_deopt_preservation.
Print Assumptions
  CPythonCallMethodDescriptor.dispatch_method_descriptor_matches_generic.
Print Assumptions
  CPythonCallMethodDescriptor.method_descriptor_runtime_guards_alone_are_unsound.
Print Assumptions
  CPythonCallMethodDescriptor.descriptor_receiver_subtype_refinement.
