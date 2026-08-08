From Stdlib Require Import List Bool Arith.
From CRIS.common Require Import CRIS.

Import ListNotations.

(** Hybrid model shared by CPython's [LOAD_ATTR_PROPERTY] and
    [LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN] specializations.  Current source
    revisions install a type version, a Python-function version, and a
    function pointer.  CPython 3.14's property route instead installs only the
    type version and function pointer and rechecks the live code shape.  The
    two protocols are modeled separately below. *)
Module CPythonLoadAttrCallable.
  Inductive call_kind : Type :=
  | KProperty
  | KGetAttribute.

  Definition expected_arity (kind : call_kind) : nat :=
    match kind with
    | KProperty => 1
    | KGetAttribute => 2
    end.

  Record py_function : Type := {
    function_id : nat;
    function_version : nat;
    function_arity : nat;
    function_result : nat;
  }.

  Inductive event : Type :=
  | EPropertyCall (function owner : nat)
  | EGetAttributeCall (function owner name : nat)
  | EPep523Hook (function owner : nat).

  Inductive lookup_behavior : Type :=
  | LookupProperty (fget : py_function)
  | LookupGetAttribute (getattribute : py_function)
  | LookupDirect (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_id : nat;
    owner_type_version : nat;
    owner_lookup_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VResult (payload : nat).

  Inductive exception : Type :=
  | EAttributeError
  | ETypeError
  | EStackUnderflow
  | EInternalInvariant.

  Record Cache : Type := {
    cached_type_version : nat;
    cached_func_version : nat;
    cached_function : py_function;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
    pep523_hooked : bool;
    frame_stack_space : bool;
    attribute_name : nat;
    (** CPython 3.14's property fast frame entry reads the live code object.
        Keep the two shape facts which are independent of positional arity
        explicit, so guard-minimality analysis can remove them separately. *)
    property_code_flags_valid : bool;
    property_kwonly_zero : bool;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition call_event
      (kind : call_kind) (s : State) (object : owner) (f : py_function)
      : event :=
    match kind with
    | KProperty => EPropertyCall (function_id f) (owner_id object)
    | KGetAttribute =>
        EGetAttributeCall
          (function_id f) (owner_id object) (attribute_name s)
    end.

  Definition finish_call
      (kind : call_kind) (s : State) (rest : list value)
      (object : owner) (f : py_function) : Outcome :=
    Normal {| stack := VResult (function_result f) :: rest;
              ip := S (ip s);
              exc := None;
              events := events s ++ [call_event kind s object f];
              pep523_hooked := pep523_hooked s;
              frame_stack_space := frame_stack_space s;
              attribute_name := attribute_name s;
              property_code_flags_valid := property_code_flags_valid s;
              property_kwonly_zero := property_kwonly_zero s |}.

  (** Generic Python frame evaluation is observable through PEP 523.  The
      specialized unchecked frame-entry path is allowed only when the hook is
      disabled, so [trusted_callable_fast] below deliberately uses
      [finish_call] rather than this hooked wrapper. *)
  Definition finish_hooked_call
      (kind : call_kind) (s : State) (rest : list value)
      (object : owner) (f : py_function) : Outcome :=
    Normal {| stack := VResult (function_result f) :: rest;
              ip := S (ip s);
              exc := None;
              events := events s ++
                [EPep523Hook (function_id f) (owner_id object);
                 call_event kind s object f];
              pep523_hooked := pep523_hooked s;
              frame_stack_space := frame_stack_space s;
              attribute_name := attribute_name s;
              property_code_flags_valid := property_code_flags_valid s;
              property_kwonly_zero := property_kwonly_zero s |}.

  Definition finish_direct
      (s : State) (rest : list value) (result : nat) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s;
              pep523_hooked := pep523_hooked s;
              frame_stack_space := frame_stack_space s;
              attribute_name := attribute_name s;
              property_code_flags_valid := property_code_flags_valid s;
              property_kwonly_zero := property_kwonly_zero s |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some e;
              events := events s;
              pep523_hooked := pep523_hooked s;
              frame_stack_space := frame_stack_space s;
              attribute_name := attribute_name s;
              property_code_flags_valid := property_code_flags_valid s;
              property_kwonly_zero := property_kwonly_zero s |}.

  Definition finish_generic_call
      (kind : call_kind) (s : State) (rest : list value)
      (object : owner) (f : py_function) : Outcome :=
    if Nat.eqb (function_arity f) (expected_arity kind) then
      if pep523_hooked s
      then finish_hooked_call kind s rest object f
      else finish_call kind s rest object f
    else raise_without_pop s ETypeError.

  (** The generic route visibly invokes the property descriptor or custom
      [__getattribute__] function. *)
  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_lookup_behavior object with
        | LookupProperty fget =>
            finish_generic_call KProperty s rest object fget
        | LookupGetAttribute getattribute =>
            finish_generic_call KGetAttribute s rest object getattribute
        | LookupDirect result => finish_direct s rest result
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition behavior_for
      (kind : call_kind) (f : py_function) : lookup_behavior :=
    match kind with
    | KProperty => LookupProperty f
    | KGetAttribute => LookupGetAttribute f
    end.

  Definition guard_callable (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (cached_type_version cache) &&
        (negb (pep523_hooked s) &&
         (Nat.eqb
            (function_version (cached_function cache))
            (cached_func_version cache) &&
          frame_stack_space s))
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest,
      stack s = VOwner object :: rest /\
      Nat.eqb
        (owner_type_version object) (cached_type_version cache) = true /\
      pep523_hooked s = false /\
      Nat.eqb
        (function_version (cached_function cache))
        (cached_func_version cache) = true /\
      frame_stack_space s = true.

  Definition callable_cache_sound
      (kind : call_kind) (cache : Cache) (s : State) : Prop :=
    (forall object rest,
       stack s = VOwner object :: rest ->
       Nat.eqb
         (owner_type_version object) (cached_type_version cache) = true ->
       owner_lookup_behavior object =
         behavior_for kind (cached_function cache)) /\
    function_arity (cached_function cache) = expected_arity kind.

  (** The entire successful frame-push/call sequence is the imaginary
      direct-uop contract.  PEP 523 and stack exhaustion are guarded out. *)
  Definition trusted_callable_fast
      (kind : call_kind) (cache : Cache) (s : State)
      (rest : list value) (object : owner) : Outcome :=
    finish_call kind s rest object (cached_function cache).

  Definition deopt (s : State) : State := s.

  Definition specialized_callable
      (kind : call_kind) (cache : Cache) (s : State) : Outcome :=
    if guard_callable cache s then
      match stack s with
      | VOwner object :: rest =>
          trusted_callable_fast kind cache s rest object
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem callable_guard_sufficient :
    forall cache s,
      guard_callable cache s = true ->
      fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace pep space name flags kwonly] Hguard.
    destruct stk as [|v rest]; first discriminate.
    destruct v as [object|result]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Htype Hremaining].
    apply andb_true_iff in Hremaining as [Hpep Hversion_space].
    apply andb_true_iff in Hversion_space as [Hversion Hspace].
    apply negb_true_iff in Hpep.
    exists object, rest.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem callable_refinement :
    forall kind cache s,
      callable_cache_sound kind cache s ->
      guard_callable cache s = true ->
      contextual_refinement
        (specialized_callable kind cache s)
        (generic_load_attr s).
  Proof.
    intros kind cache s [Hsound Harity] Hguard.
    destruct (callable_guard_sufficient cache s Hguard)
      as (object & rest & Hstack & Htype & Hpep & Hversion & Hspace).
    pose proof (Hsound object rest Hstack Htype) as Hbehavior.
    unfold contextual_refinement, specialized_callable.
    rewrite Hguard. rewrite Hstack.
    unfold generic_load_attr.
    rewrite Hstack. rewrite Hbehavior.
    destruct kind; simpl in Harity |- *;
      unfold finish_generic_call;
      rewrite Harity;
      rewrite Nat.eqb_refl;
      rewrite Hpep;
      reflexivity.
  Qed.

  Theorem callable_deopt_preservation :
    forall cache s,
      guard_callable cache s = false ->
      contextual_refinement
        (generic_load_attr (deopt s))
        (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch
      (kind : call_kind) (cache : Cache) (s : State) : Outcome :=
    match specialized_callable kind cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall kind cache s,
      callable_cache_sound kind cache s ->
      dispatch kind cache s = generic_load_attr s.
  Proof.
    intros kind cache s Hsound.
    destruct (guard_callable cache s) eqn:Hguard.
    - unfold dispatch.
      pose proof (callable_refinement kind cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq.
      rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; first reflexivity.
      destruct v as [object|result]; try reflexivity.
      destruct (owner_lookup_behavior object); try reflexivity;
        unfold finish_generic_call;
        destruct (Nat.eqb _ _); try reflexivity;
        destruct (pep523_hooked s); reflexivity.
    - unfold dispatch, specialized_callable.
      rewrite Hguard. reflexivity.
  Qed.

  (** CPython 3.14's property specialization does not cache or compare a
      function version.  It keeps the property getter pointer stable through
      the owner type version and rechecks the live function's frame shape
      immediately before entering it.  This protocol is intentionally
      separate from [guard_callable]. *)
  Record PropertyCodeShapeCache : Type := {
    property_cached_type_version : nat;
    property_cached_function : py_function;
  }.

  Definition property_frame_shape (f : py_function) : bool :=
    Nat.eqb (function_arity f) 1.

  Definition guard_property_code_shape
      (cache : PropertyCodeShapeCache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb
          (owner_type_version object)
          (property_cached_type_version cache) &&
        (negb (pep523_hooked s) &&
         (property_code_flags_valid s &&
          (property_kwonly_zero s &&
           (property_frame_shape (property_cached_function cache) &&
            frame_stack_space s))))
    | _ => false
    end.

  Definition property_code_shape_fast_path_precondition
      (cache : PropertyCodeShapeCache) (s : State) : Prop :=
    exists object rest,
      stack s = VOwner object :: rest /\
      Nat.eqb
        (owner_type_version object)
        (property_cached_type_version cache) = true /\
      pep523_hooked s = false /\
      property_code_flags_valid s = true /\
      property_kwonly_zero s = true /\
      property_frame_shape (property_cached_function cache) = true /\
      frame_stack_space s = true.

  Definition property_code_shape_cache_sound
      (cache : PropertyCodeShapeCache) (s : State) : Prop :=
    forall object rest,
      stack s = VOwner object :: rest ->
      Nat.eqb
        (owner_type_version object)
        (property_cached_type_version cache) = true ->
      owner_lookup_behavior object =
        LookupProperty (property_cached_function cache).

  Definition trusted_property_code_shape_fast
      (cache : PropertyCodeShapeCache) (s : State)
      (rest : list value) (object : owner) : Outcome :=
    finish_call KProperty s rest object (property_cached_function cache).

  Definition specialized_property_code_shape
      (cache : PropertyCodeShapeCache) (s : State) : Outcome :=
    if guard_property_code_shape cache s then
      match stack s with
      | VOwner object :: rest =>
          trusted_property_code_shape_fast cache s rest object
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Theorem property_code_shape_guard_sufficient :
    forall cache s,
      guard_property_code_shape cache s = true ->
      property_code_shape_fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace pep space name flags kwonly] Hguard.
    destruct stk as [|v rest]; first discriminate.
    destruct v as [object|result]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Htype Hremaining].
    apply andb_true_iff in Hremaining as [Hpep Hflags_remaining].
    apply andb_true_iff in Hflags_remaining as [Hflags Hkw_remaining].
    apply andb_true_iff in Hkw_remaining as [Hkw Hshape_space].
    apply andb_true_iff in Hshape_space as [Hshape Hspace].
    apply negb_true_iff in Hpep.
    exists object, rest.
    repeat split; assumption || reflexivity.
  Qed.

  Theorem property_code_shape_refinement :
    forall cache s,
      property_code_shape_cache_sound cache s ->
      guard_property_code_shape cache s = true ->
      contextual_refinement
        (specialized_property_code_shape cache s)
        (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (property_code_shape_guard_sufficient cache s Hguard)
      as (object & rest & Hstack & Htype & Hpep & Hflags & Hkw &
          Hshape & Hspace).
    pose proof (Hsound object rest Hstack Htype) as Hbehavior.
    unfold contextual_refinement, specialized_property_code_shape.
    rewrite Hguard. rewrite Hstack.
    unfold generic_load_attr. rewrite Hstack. rewrite Hbehavior.
    unfold finish_generic_call. simpl.
    unfold property_frame_shape in Hshape.
    rewrite Hshape. rewrite Hpep. reflexivity.
  Qed.

  Definition dispatch_property_code_shape
      (cache : PropertyCodeShapeCache) (s : State) : Outcome :=
    match specialized_property_code_shape cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_property_code_shape_matches_generic :
    forall cache s,
      property_code_shape_cache_sound cache s ->
      dispatch_property_code_shape cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard_property_code_shape cache s) eqn:Hguard.
    - unfold dispatch_property_code_shape.
      pose proof
        (property_code_shape_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq. rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; first reflexivity.
      destruct v as [object|result]; try reflexivity.
      destruct (owner_lookup_behavior object); try reflexivity;
        unfold finish_generic_call;
        destruct (Nat.eqb _ _); try reflexivity;
        destruct (pep523_hooked s); reflexivity.
    - unfold dispatch_property_code_shape, specialized_property_code_shape.
      rewrite Hguard. reflexivity.
  Qed.

  Record PropertyCodeShapeConstruction : Type := {
    property_captured_type_version : nat;
    property_captured_function : py_function;
    property_captured_type_version_nonzero :
      property_captured_type_version <> 0;
    property_captured_function_arity :
      function_arity property_captured_function = 1;
    property_captured_non_method_oparg : bool;
    property_captured_non_method_oparg_valid :
      property_captured_non_method_oparg = true;
  }.

  Definition install_property_code_shape_cache
      (construction : PropertyCodeShapeConstruction)
      : PropertyCodeShapeCache :=
    {| property_cached_type_version :=
         property_captured_type_version construction;
       property_cached_function := property_captured_function construction |}.

  Definition property_code_shape_invalidation_contract
      (construction : PropertyCodeShapeConstruction) : Prop :=
    forall object,
      owner_type_version object =
        property_captured_type_version construction ->
      owner_lookup_behavior object =
        LookupProperty (property_captured_function construction).

  Theorem installed_property_code_shape_cache_sound :
    forall construction,
      property_code_shape_invalidation_contract construction ->
      forall s,
        property_code_shape_cache_sound
          (install_property_code_shape_cache construction) s.
  Proof.
    intros construction Hinvalidation s object rest Hstack Hversion.
    apply Nat.eqb_eq in Hversion.
    apply Hinvalidation. exact Hversion.
  Qed.

  Record PropertyCodeShapeInstalledInput : Type := {
    property_installed_construction : PropertyCodeShapeConstruction;
    property_installed_state : State;
    property_installed_invalidation :
      property_code_shape_invalidation_contract
        property_installed_construction;
  }.

  Definition property_installed_cache
      (input : PropertyCodeShapeInstalledInput) : PropertyCodeShapeCache :=
    install_property_code_shape_cache
      (property_installed_construction input).

  Theorem property_input_cache_sound :
    forall input,
      property_code_shape_cache_sound
        (property_installed_cache input) (property_installed_state input).
  Proof.
    intros input. apply installed_property_code_shape_cache_sound.
    exact (property_installed_invalidation input).
  Qed.

  Record CallableConstruction (kind : call_kind) : Type := {
    captured_type_version : nat;
    captured_func_version : nat;
    captured_function : py_function;
    captured_type_version_nonzero : captured_type_version <> 0;
    captured_func_version_nonzero : captured_func_version <> 0;
    captured_function_version :
      function_version captured_function = captured_func_version;
    captured_function_arity :
      function_arity captured_function = expected_arity kind;
    captured_non_method_oparg : bool;
    captured_non_method_oparg_valid : captured_non_method_oparg = true;
  }.

  Definition install_callable_cache {kind}
      (construction : CallableConstruction kind) : Cache :=
    {| cached_type_version := captured_type_version kind construction;
       cached_func_version := captured_func_version kind construction;
       cached_function := captured_function kind construction |}.

  (** Descriptor classification is represented separately from invalidation.
      The source extractor chooses [kind] from the successful C switch case
      and joins the function written into the cache. *)
  Record DescriptorAnalysis (kind : call_kind)
      (construction : CallableConstruction kind) : Type := {
    analyzed_behavior : lookup_behavior;
    analyzed_case_sound :
      analyzed_behavior =
        behavior_for kind (captured_function kind construction);
  }.

  Definition canonical_descriptor_analysis kind
      (construction : CallableConstruction kind)
      : DescriptorAnalysis kind construction :=
    {| analyzed_behavior :=
         behavior_for kind (captured_function kind construction);
       analyzed_case_sound := eq_refl |}.

  (** This is the remaining semantic boundary: CPython must invalidate the
      captured type version whenever lookup behavior changes.  Descriptor
      case selection and cache-field provenance are no longer included in
      this premise. *)
  Definition type_version_invalidation_contract kind
      (construction : CallableConstruction kind)
      (analysis : DescriptorAnalysis kind construction) : Prop :=
    forall object,
      owner_type_version object = captured_type_version kind construction ->
      owner_lookup_behavior object =
        analyzed_behavior kind construction analysis.

  Theorem installed_callable_cache_sound :
    forall kind (construction : CallableConstruction kind)
      (analysis : DescriptorAnalysis kind construction),
      type_version_invalidation_contract kind construction analysis ->
      forall s,
        callable_cache_sound kind (install_callable_cache construction) s.
  Proof.
    intros kind construction analysis Hinvalidation s.
    split.
    - intros object rest Hstack Hversion.
      apply Nat.eqb_eq in Hversion.
      pose proof (Hinvalidation object Hversion) as Hbehavior.
      rewrite (analyzed_case_sound kind construction analysis) in Hbehavior.
      exact Hbehavior.
    - exact (captured_function_arity kind construction).
  Qed.

  Record CertifiedInput (kind : call_kind) : Type := {
    input_construction : CallableConstruction kind;
    input_state : State;
    input_invalidation :
      type_version_invalidation_contract kind input_construction
        (canonical_descriptor_analysis kind input_construction);
  }.

  Definition input_cache {kind} (input : CertifiedInput kind) : Cache :=
    install_callable_cache (input_construction kind input).

  Theorem input_cache_sound :
    forall kind (input : CertifiedInput kind),
      callable_cache_sound kind (input_cache input) (input_state kind input).
  Proof.
    intros kind input.
    apply (installed_callable_cache_sound kind
      (input_construction kind input)
      (canonical_descriptor_analysis kind (input_construction kind input))).
    exact (input_invalidation kind input).
  Qed.
End CPythonLoadAttrCallable.

Print Assumptions CPythonLoadAttrCallable.callable_refinement.
Print Assumptions CPythonLoadAttrCallable.installed_callable_cache_sound.
Print Assumptions CPythonLoadAttrCallable.dispatch_matches_generic.
Print Assumptions CPythonLoadAttrCallable.property_code_shape_refinement.
Print Assumptions
  CPythonLoadAttrCallable.dispatch_property_code_shape_matches_generic.
