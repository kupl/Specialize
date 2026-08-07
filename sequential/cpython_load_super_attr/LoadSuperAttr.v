From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** A hybrid logical model of CPython 3.15's [LOAD_SUPER_ATTR_ATTR] and
    [LOAD_SUPER_ATTR_METHOD] specializations.

    The ATTR opcode is compared at the opcode boundary.  METHOD deliberately
    uses a call-context observation: the generic opcode produces a bound
    callable plus NULL, while the fast opcode may produce an unbound method
    descriptor plus [self].  Those raw stacks are different, but the
    compiler-certified following CALL observes the same call. *)
Module CPythonLoadSuperAttr.
  Inductive SuperAttrKind : Type :=
  | SuperAttrPlain
  | SuperAttrMethod.

  Definition is_method_kind (kind : SuperAttrKind) : bool :=
    match kind with
    | SuperAttrPlain => false
    | SuperAttrMethod => true
    end.

  Record self_object : Type := {
    self_id : nat;
    self_uses_generic_getattro : bool;
  }.

  Inductive lookup_behavior : Type :=
  | LookupValue (payload : nat)
  | LookupDescriptor (descriptor payload : nat)
  | LookupMethodDescriptor (function call_result : nat)
  | LookupMissing
  | LookupRaises (code : nat).

  Inductive value : Type :=
  | VExactSuper
  | VShadowSuper
  | VType (type_id : nat)
  | VNonType
  | VSelf (object : self_object)
  | VResult (payload : nat)
  | VCallable (function call_result : nat)
  | VBoundCallable (function receiver call_result : nat)
  | VNull.

  Inductive exception : Type :=
  | ETypeError
  | EAttributeError
  | ELookupError (code : nat)
  | ENotCallable
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorGet (descriptor receiver : nat)
  | EMethodCall (function receiver : nat).

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    requested_method : bool;
    name_is_dunder_class : bool;
    super_lookup_behavior : lookup_behavior;
    method_followed_by_call : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition result_stack
      (kind : SuperAttrKind) (result : value) (rest : list value)
      : list value :=
    match kind with
    | SuperAttrPlain => result :: rest
    | SuperAttrMethod => VNull :: result :: rest
    end.

  Definition finish_value
      (kind : SuperAttrKind) (s : State) (rest : list value) (result : value)
      : Outcome :=
    Normal {| stack := result_stack kind result rest;
              ip := S (ip s);
              exc := None;
              events := events s;
              requested_method := requested_method s;
              name_is_dunder_class := name_is_dunder_class s;
              super_lookup_behavior := super_lookup_behavior s;
              method_followed_by_call := method_followed_by_call s |}.

  Definition finish_descriptor
      (kind : SuperAttrKind) (s : State) (rest : list value)
      (object : self_object) (descriptor payload : nat) : Outcome :=
    Normal {| stack := result_stack kind (VResult payload) rest;
              ip := S (ip s);
              exc := None;
              events := events s ++ [EDescriptorGet descriptor (self_id object)];
              requested_method := requested_method s;
              name_is_dunder_class := name_is_dunder_class s;
              super_lookup_behavior := super_lookup_behavior s;
              method_followed_by_call := method_followed_by_call s |}.

  Definition finish_unbound_method
      (s : State) (rest : list value) (object : self_object)
      (function call_result : nat) : Outcome :=
    Normal {| stack :=
                VSelf object :: VCallable function call_result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s;
              requested_method := requested_method s;
              name_is_dunder_class := name_is_dunder_class s;
              super_lookup_behavior := super_lookup_behavior s;
              method_followed_by_call := method_followed_by_call s |}.

  Definition raise_without_pop (s : State) (error : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some error;
              events := events s;
              requested_method := requested_method s;
              name_is_dunder_class := name_is_dunder_class s;
              super_lookup_behavior := super_lookup_behavior s;
              method_followed_by_call := method_followed_by_call s |}.

  (** Imaginary specification for [do_super_lookup].  Descriptor execution
      remains visible.  Only the method-descriptor branch may defer binding
      until CALL, and only when [tp_getattro] is [PyObject_GenericGetAttr]. *)
  Definition trusted_direct_lookup
      (kind : SuperAttrKind) (request_unbound : bool) (s : State)
      (rest : list value) (object : self_object) : Outcome :=
    match super_lookup_behavior s with
    | LookupValue payload => finish_value kind s rest (VResult payload)
    | LookupDescriptor descriptor payload =>
        finish_descriptor kind s rest object descriptor payload
    | LookupMethodDescriptor function call_result =>
        match kind with
        | SuperAttrPlain =>
            finish_value kind s rest
              (VBoundCallable function (self_id object) call_result)
        | SuperAttrMethod =>
            if request_unbound
            then finish_unbound_method s rest object function call_result
            else finish_value kind s rest
              (VBoundCallable function (self_id object) call_result)
        end
    | LookupMissing => raise_without_pop s EAttributeError
    | LookupRaises code => raise_without_pop s (ELookupError code)
    end.

  Definition super_type_marker : nat := 1000.
  Definition shadow_super_marker : nat := 1001.

  (** The generic route constructs an exact [super] object and invokes
      [PyObject_GetAttr].  [super_getattro] treats [__class__] specially. *)
  Definition generic_super_lookup
      (kind : SuperAttrKind) (s : State) (rest : list value)
      (object : self_object) : Outcome :=
    if name_is_dunder_class s
    then finish_value kind s rest (VResult super_type_marker)
    else trusted_direct_lookup kind false s rest object.

  Definition generic_load_super_attr
      (kind : SuperAttrKind) (s : State) : Outcome :=
    match stack s with
    | VExactSuper :: VType _ :: VSelf object :: rest =>
        generic_super_lookup kind s rest object
    | VShadowSuper :: _ :: _ :: rest =>
        finish_value kind s rest (VResult shadow_super_marker)
    | _ :: _ :: _ :: _ => raise_without_pop s ETypeError
    | _ => raise_without_pop s EStackUnderflow
    end.

  Definition guard_super_attr (_kind : SuperAttrKind) (s : State) : bool :=
    match stack s with
    | VExactSuper :: VType _ :: VSelf _ :: _ => true
    | _ => false
    end.

  Definition fast_path_precondition
      (_kind : SuperAttrKind) (s : State) : Prop :=
    exists class_id object rest,
      stack s = VExactSuper :: VType class_id :: VSelf object :: rest.

  (** Source-side facts not rechecked by the specialized uops.  The compiler
      excludes [__class__], encodes the method bit, and emits METHOD only as
      the callable producer of a following CALL/CALL_KW. *)
  Definition installation_precondition
      (kind : SuperAttrKind) (s : State) : Prop :=
    requested_method s = is_method_kind kind /\
    name_is_dunder_class s = false /\
    match kind with
    | SuperAttrPlain => True
    | SuperAttrMethod => method_followed_by_call s = true
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_super_attr
      (kind : SuperAttrKind) (s : State) : Outcome :=
    if guard_super_attr kind s then
      match stack s with
      | VExactSuper :: VType _ :: VSelf object :: rest =>
          match kind with
          | SuperAttrPlain => trusted_direct_lookup kind false s rest object
          | SuperAttrMethod =>
              trusted_direct_lookup kind
                (self_uses_generic_getattro object) s rest object
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition observe_call_state (s : State) : Outcome :=
    match stack s with
    | VNull :: VBoundCallable function receiver result :: rest =>
        Normal {| stack := VResult result :: rest;
                  ip := S (ip s);
                  exc := None;
                  events := events s ++ [EMethodCall function receiver];
                  requested_method := requested_method s;
                  name_is_dunder_class := name_is_dunder_class s;
                  super_lookup_behavior := super_lookup_behavior s;
                  method_followed_by_call := method_followed_by_call s |}
    | VSelf object :: VCallable function result :: rest =>
        Normal {| stack := VResult result :: rest;
                  ip := S (ip s);
                  exc := None;
                  events := events s ++
                    [EMethodCall function (self_id object)];
                  requested_method := requested_method s;
                  name_is_dunder_class := name_is_dunder_class s;
                  super_lookup_behavior := super_lookup_behavior s;
                  method_followed_by_call := method_followed_by_call s |}
    | VNull :: _ :: _ => raise_without_pop s ENotCallable
    | _ => raise_without_pop s EInternalInvariant
    end.

  (** The METHOD specialization is observed one instruction later, at the
      compiler-certified CALL/CALL_KW boundary.  Keeping this observation as
      a named, non-dependent function also gives generated certificates and
      CRIS wrappers one canonical expression for that boundary. *)
  Definition observe_method (out : Outcome) : Outcome :=
    match out with
    | Normal s => observe_call_state s
    | Raised s => Raised s
    | Deoptimized s => Deoptimized s
    end.

  Definition observe (kind : SuperAttrKind) (out : Outcome) : Outcome :=
    match kind with
    | SuperAttrPlain => out
    | SuperAttrMethod => observe_method out
    end.

  Definition contextual_refinement
      (kind : SuperAttrKind) (implementation specification : Outcome) : Prop :=
    observe kind implementation = observe kind specification.

  Theorem super_attr_guard_sufficient :
    forall kind s,
      guard_super_attr kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind [stk pc pending trace requested dunder behavior follows] Hguard.
    destruct stk as [|vglobal stk1]; try discriminate.
    destruct vglobal; try discriminate.
    destruct stk1 as [|vclass stk2]; try discriminate.
    destruct vclass; try discriminate.
    destruct stk2 as [|vself rest]; try discriminate.
    destruct vself; try discriminate.
    eexists _, _, _. reflexivity.
  Qed.

  Theorem super_attr_refinement :
    forall kind s,
      installation_precondition kind s ->
      guard_super_attr kind s = true ->
      contextual_refinement kind
        (specialized_super_attr kind s)
        (generic_load_super_attr kind s).
  Proof.
    intros kind [stk pc pending trace requested dunder behavior follows]
      Hinstall Hguard.
    destruct Hinstall as [Hrequested [Hdunder Hcontext]].
    destruct stk as [|vglobal stk1]; try discriminate.
    destruct vglobal; try discriminate.
    destruct stk1 as [|vclass stk2]; try discriminate.
    destruct vclass; try discriminate.
    destruct stk2 as [|vself rest]; try discriminate.
    destruct vself as [| | | |object| | | |]; try discriminate.
    simpl in Hdunder. subst dunder.
    unfold contextual_refinement, specialized_super_attr,
      generic_load_super_attr, generic_super_lookup.
    simpl.
    destruct kind; simpl in Hrequested, Hcontext |- *.
    - destruct behavior; reflexivity.
    - destruct behavior; try reflexivity.
      destruct object as [receiver generic_getattro].
      destruct generic_getattro; reflexivity.
  Qed.

  Theorem super_attr_deopt_preservation :
    forall kind s,
      guard_super_attr kind s = false ->
      contextual_refinement kind
        (generic_load_super_attr kind (deopt s))
        (generic_load_super_attr kind s).
  Proof. reflexivity. Qed.

  Definition dispatch (kind : SuperAttrKind) (s : State) : Outcome :=
    if guard_super_attr kind s
    then specialized_super_attr kind s
    else generic_load_super_attr kind (deopt s).

  Theorem dispatch_matches_generic :
    forall kind s,
      installation_precondition kind s ->
      contextual_refinement kind
        (dispatch kind s) (generic_load_super_attr kind s).
  Proof.
    intros kind s Hinstall.
    unfold dispatch.
    destruct (guard_super_attr kind s) eqn:Hguard.
    - apply super_attr_refinement; assumption.
    - reflexivity.
  Qed.

  (** The compiler exclusion is semantically necessary: direct
      [_PySuper_Lookup] does not implement [super_getattro]'s [__class__]
      special case. *)
  Definition dunder_class_counterexample : State :=
    {| stack :=
         [VExactSuper; VType 10;
          VSelf {| self_id := 20; self_uses_generic_getattro := true |}];
       ip := 0; exc := None; events := [];
       requested_method := false;
       name_is_dunder_class := true;
       super_lookup_behavior := LookupValue 7;
       method_followed_by_call := false |}.

  Example dunder_class_guard_alone_is_unsound :
    guard_super_attr SuperAttrPlain dunder_class_counterexample = true /\
    ~ contextual_refinement SuperAttrPlain
        (specialized_super_attr SuperAttrPlain dunder_class_counterexample)
        (generic_load_super_attr SuperAttrPlain dunder_class_counterexample).
  Proof. split; simpl; [reflexivity|discriminate]. Qed.

  Definition method_shape_example : State :=
    {| stack :=
         [VExactSuper; VType 10;
          VSelf {| self_id := 20; self_uses_generic_getattro := true |}];
       ip := 0; exc := None; events := [];
       requested_method := true;
       name_is_dunder_class := false;
       super_lookup_behavior := LookupMethodDescriptor 30 40;
       method_followed_by_call := true |}.

  Example method_raw_stacks_differ_but_call_context_refines :
    specialized_super_attr SuperAttrMethod method_shape_example <>
      generic_load_super_attr SuperAttrMethod method_shape_example /\
    contextual_refinement SuperAttrMethod
      (specialized_super_attr SuperAttrMethod method_shape_example)
      (generic_load_super_attr SuperAttrMethod method_shape_example).
  Proof. split; simpl; [discriminate|reflexivity]. Qed.
End CPythonLoadSuperAttr.

Print Assumptions CPythonLoadSuperAttr.super_attr_guard_sufficient.
Print Assumptions CPythonLoadSuperAttr.super_attr_refinement.
Print Assumptions CPythonLoadSuperAttr.super_attr_deopt_preservation.
Print Assumptions CPythonLoadSuperAttr.dispatch_matches_generic.
Print Assumptions CPythonLoadSuperAttr.dunder_class_guard_alone_is_unsound.
Print Assumptions
  CPythonLoadSuperAttr.method_raw_stacks_differ_but_call_context_refines.
