From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical model shared by the five CPython 3.15 LOAD_ATTR variants that
    cache a borrowed class descriptor in [_PyLoadMethodCache].  Descriptor
    classification, layout preservation, borrowed-reference lifetime, and
    recursive type-version invalidation form one explicit hybrid contract. *)
Module CPythonLoadAttrMethod.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorCall
  | EUserGetAttribute
  | EInstanceLookup.

  Inductive specialization_kind : Type :=
  | MethodWithValues
  | MethodWithValuesTypeVersionOnly
  | MethodNoDict
  | MethodLazyDict
  | NondescriptorWithValues
  | NondescriptorWithValuesTypeVersionOnly
  | NondescriptorNoDict.

  Definition is_method_kind (kind : specialization_kind) : bool :=
    match kind with
    | MethodWithValues | MethodWithValuesTypeVersionOnly
    | MethodNoDict | MethodLazyDict => true
    | NondescriptorWithValues | NondescriptorWithValuesTypeVersionOnly
    | NondescriptorNoDict => false
    end.

  Inductive lookup_behavior : Type :=
  | LookupMethod (descriptor : nat)
  | LookupNondescriptor (descriptor : nat)
  | LookupDescriptor (result : nat)
  | LookupUserCode (result : nat)
  | LookupInstance (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_type_version : nat;
    owner_inline_values_valid : bool;
    owner_keys_version : nat;
    owner_dict_present_at : nat -> bool;
    owner_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VDescriptor (descriptor : nat)
  | VResult (payload : nat)
  | VSelf (object : owner)
  | VNull.

  Record Cache : Type := {
    cache_kind : specialization_kind;
    expected_type_version : nat;
    expected_keys_version : nat;
    cached_dict_offset : nat;
    cached_descriptor : nat;
  }.

  Record State : Type := {
    stack : list value;
    ip : nat;
    exc : option exception;
    events : list event;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | Deoptimized (state : State).

  Definition result_stack
      (kind : specialization_kind) (object : owner) (descriptor : nat)
      (rest : list value) : list value :=
    if is_method_kind kind
    then VSelf object :: VDescriptor descriptor :: rest
    else VDescriptor descriptor :: rest.

  Definition finish_cached
      (kind : specialization_kind) (s : State) (object : owner)
      (rest : list value) (descriptor : nat) : Outcome :=
    Normal {| stack := result_stack kind object descriptor rest;
              ip := S (ip s); exc := None; events := events s |}.

  Definition finish_result
      (s : State) (rest : list value) (result : nat) (ev : event) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s); exc := None; events := events s ++ [ev] |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s; ip := ip s; exc := Some e;
              events := events s |}.

  Definition generic_load_attr (kind : specialization_kind) (s : State)
      : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_generic_behavior object with
        | LookupMethod descriptor =>
            finish_cached MethodWithValues s object rest descriptor
        | LookupNondescriptor descriptor =>
            finish_cached NondescriptorWithValues s object rest descriptor
        | LookupDescriptor result =>
            finish_result s rest result EDescriptorCall
        | LookupUserCode result =>
            finish_result s rest result EUserGetAttribute
        | LookupInstance result =>
            finish_result s rest result EInstanceLookup
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition behavior_for
      (kind : specialization_kind) (descriptor : nat) : lookup_behavior :=
    if is_method_kind kind
    then LookupMethod descriptor
    else LookupNondescriptor descriptor.

  Definition profile_guard (cache : Cache) (object : owner) : bool :=
    match cache_kind cache with
    | MethodWithValues | NondescriptorWithValues =>
        owner_inline_values_valid object &&
        Nat.eqb (owner_keys_version object) (expected_keys_version cache)
    | MethodWithValuesTypeVersionOnly
    | NondescriptorWithValuesTypeVersionOnly =>
        owner_inline_values_valid object
    | MethodNoDict | NondescriptorNoDict => true
    | MethodLazyDict =>
        negb (owner_dict_present_at object (cached_dict_offset cache))
    end.

  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        profile_guard cache object
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest,
      stack s = VOwner object :: rest /\
      owner_type_version object = expected_type_version cache /\
      profile_guard cache object = true.

  (** This is the residual trusted boundary after source extraction has joined
      the installer writes to the execution reads.  A matching version and
      profile-specific runtime guards preserve descriptor routing and the
      lifetime of the borrowed cached descriptor. *)
  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall object rest,
      stack s = VOwner object :: rest ->
      owner_type_version object = expected_type_version cache ->
      profile_guard cache object = true ->
      owner_generic_behavior object =
        behavior_for (cache_kind cache) (cached_descriptor cache).

  Definition trusted_cached_descriptor (cache : Cache) : nat :=
    cached_descriptor cache.

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VOwner object :: rest =>
          finish_cached (cache_kind cache) s object rest
            (trusted_cached_descriptor cache)
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem guard_sufficient :
    forall cache s,
      guard cache s = true -> fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|descriptor|result|object|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hversion Hprofile].
    apply Nat.eqb_eq in Hversion.
    exists object, rest. repeat split; assumption || reflexivity.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s)
        (generic_load_attr (cache_kind cache) s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & Hstack & Hversion & Hprofile).
    pose proof (Hsound object rest Hstack Hversion Hprofile) as Hbehavior.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack.
    unfold generic_load_attr. rewrite Hstack, Hbehavior.
    unfold behavior_for, trusted_cached_descriptor, finish_cached, result_stack.
    destruct (cache_kind cache); reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement
        (generic_load_attr (cache_kind cache) (deopt s))
        (generic_load_attr (cache_kind cache) s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    if guard cache s
    then specialized cache s
    else generic_load_attr (cache_kind cache) (deopt s).

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      dispatch cache s = generic_load_attr (cache_kind cache) s.
  Proof.
    intros cache s Hsound. unfold dispatch.
    destruct (guard cache s) eqn:Hguard; [|reflexivity].
    apply guarded_refinement; assumption.
  Qed.
End CPythonLoadAttrMethod.

Print Assumptions CPythonLoadAttrMethod.guard_sufficient.
Print Assumptions CPythonLoadAttrMethod.guarded_refinement.
Print Assumptions CPythonLoadAttrMethod.deopt_preservation.
Print Assumptions CPythonLoadAttrMethod.dispatch_matches_generic.
