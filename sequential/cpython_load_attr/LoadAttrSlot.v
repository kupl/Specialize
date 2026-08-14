From Stdlib Require Import List Bool Arith.

Import ListNotations.

(** Logical model of CPython 3.15's [LOAD_ATTR_SLOT]. The unrestricted opcode
    theorem still accepts [cache_sound] for arbitrary external states. The
    source-installed path instead constructs state from an installer snapshot
    and a classified relation-preserving or version-invalidating transition,
    and derives [cache_sound] without a caller routing contract. *)
Module CPythonLoadAttrSlot.
  Inductive exception : Type :=
  | EAttributeError
  | EStackUnderflow
  | EInternalInvariant.

  Inductive event : Type :=
  | EDescriptorCall
  | EUserGetAttribute.

  Inductive lookup_behavior : Type :=
  | LookupSlot (offset : nat)
  | LookupDescriptor (result : nat)
  | LookupUserCode (result : nat)
  | LookupMissing.

  Record owner : Type := {
    owner_type_version : nat;
    owner_memory : nat -> option nat;
    owner_generic_behavior : lookup_behavior;
  }.

  Inductive value : Type :=
  | VOwner (object : owner)
  | VResult (payload : nat)
  | VNull.

  Record Cache : Type := {
    expected_type_version : nat;
    cached_offset : nat;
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

  Definition finish (s : State) (rest : list value) (result : nat) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s |}.

  Definition finish_with_event
      (s : State) (rest : list value) (result : nat) (ev : event) : Outcome :=
    Normal {| stack := VResult result :: rest;
              ip := S (ip s);
              exc := None;
              events := events s ++ [ev] |}.

  Definition raise_without_pop (s : State) (e : exception) : Outcome :=
    Raised {| stack := stack s;
              ip := ip s;
              exc := Some e;
              events := events s |}.

  Definition generic_load_attr (s : State) : Outcome :=
    match stack s with
    | VOwner object :: rest =>
        match owner_generic_behavior object with
        | LookupSlot offset =>
            match owner_memory object offset with
            | Some result => finish s rest result
            | None => raise_without_pop s EAttributeError
            end
        | LookupDescriptor result =>
            finish_with_event s rest result EDescriptorCall
        | LookupUserCode result =>
            finish_with_event s rest result EUserGetAttribute
        | LookupMissing => raise_without_pop s EAttributeError
        end
    | _ :: _ => raise_without_pop s EAttributeError
    | [] => raise_without_pop s EStackUnderflow
    end.

  Definition present (entry : option nat) : bool :=
    match entry with Some _ => true | None => false end.

  (** The non-null check in [_LOAD_ATTR_SLOT] is part of the guard.  The
      free-threaded incref retry is outside this initial GIL-mode profile. *)
  Definition guard (cache : Cache) (s : State) : bool :=
    match stack s with
    | VOwner object :: _ =>
        Nat.eqb (owner_type_version object) (expected_type_version cache) &&
        present (owner_memory object (cached_offset cache))
    | _ => false
    end.

  Definition fast_path_precondition (cache : Cache) (s : State) : Prop :=
    exists object rest result,
      stack s = VOwner object :: rest /\
      owner_type_version object = expected_type_version cache /\
      owner_memory object (cached_offset cache) = Some result.

  (** Imaginary specification for the hybrid boundary.  It connects the
      source-level descriptor classification and cached byte offset to the
      generic lookup path for every object retaining the captured version. *)
  Definition cache_sound (cache : Cache) (s : State) : Prop :=
    forall object rest result,
      stack s = VOwner object :: rest ->
      owner_type_version object = expected_type_version cache ->
      owner_memory object (cached_offset cache) = Some result ->
      owner_generic_behavior object = LookupSlot (cached_offset cache).

  (** Installer snapshot for the two source routes that produce
      [LOAD_ATTR_SLOT].  The classification itself remains provenance in the
      generated construction certificate; the semantic payload is the
      captured type version and byte offset. *)
  Record SlotCacheConstruction : Type := {
    captured_type_version : nat;
    captured_offset : nat;
    captured_version_nonzero : captured_type_version <> 0;
  }.

  Definition install_slot_cache (construction : SlotCacheConstruction)
      : Cache :=
    {| expected_type_version := captured_type_version construction;
       cached_offset := captured_offset construction |}.

  (** Source-classified relation transitions.  Object/member value writes are
      represented by the arbitrary [memory] argument below: they never change
      the name-to-offset route, and a deletion makes the non-null guard fail.
      Type or recursive subclass mutation may change the route, but CPython
      clears the guarded version first. *)
  Inductive SlotMutationTransition : Type :=
  | SlotNoRelevantMutation
  | SlotValueRelationPreserved
  | SlotExactNameRelationRevalidated
  | SlotTypeVersionInvalidated (post_route : lookup_behavior)
  | SlotRecursiveSubclassVersionInvalidated (post_route : lookup_behavior).

  Definition slot_transition_version
      (construction : SlotCacheConstruction)
      (transition : SlotMutationTransition) : nat :=
    match transition with
    | SlotTypeVersionInvalidated _
    | SlotRecursiveSubclassVersionInvalidated _ => 0
    | _ => captured_type_version construction
    end.

  Definition slot_transition_route
      (construction : SlotCacheConstruction)
      (transition : SlotMutationTransition) : lookup_behavior :=
    match transition with
    | SlotTypeVersionInvalidated route
    | SlotRecursiveSubclassVersionInvalidated route => route
    | _ => LookupSlot (captured_offset construction)
    end.

  Definition slot_protocol_owner
      (construction : SlotCacheConstruction)
      (transition : SlotMutationTransition)
      (memory : nat -> option nat) : owner :=
    {| owner_type_version := slot_transition_version construction transition;
       owner_memory := memory;
       owner_generic_behavior := slot_transition_route construction transition |}.

  Theorem guarded_slot_transition_preserves_installed_route :
    forall construction transition memory,
      owner_type_version (slot_protocol_owner construction transition memory) =
        captured_type_version construction ->
      owner_generic_behavior (slot_protocol_owner construction transition memory) =
        LookupSlot (captured_offset construction).
  Proof.
    intros construction transition memory Hversion.
    destruct transition; simpl in Hversion |- *; try reflexivity.
    - exfalso. apply (captured_version_nonzero construction).
      symmetry. exact Hversion.
    - exfalso. apply (captured_version_nonzero construction).
      symmetry. exact Hversion.
  Qed.

  (** Source-installed input contains only installer data, a classified
      transition, and ordinary runtime data.  In particular, callers no
      longer provide [cache_sound] or a type-version/layout theorem. *)
  Record SlotCertifiedInput : Type := {
    slot_input_construction : SlotCacheConstruction;
    slot_input_transition : SlotMutationTransition;
    slot_input_memory : nat -> option nat;
    slot_input_rest : list value;
    slot_input_ip : nat;
    slot_input_exception : option exception;
    slot_input_events : list event;
  }.

  Definition slot_input_owner (input : SlotCertifiedInput) : owner :=
    slot_protocol_owner
      (slot_input_construction input)
      (slot_input_transition input)
      (slot_input_memory input).

  Definition slot_input_state (input : SlotCertifiedInput) : State :=
    {| stack := VOwner (slot_input_owner input) :: slot_input_rest input;
       ip := slot_input_ip input;
       exc := slot_input_exception input;
       events := slot_input_events input |}.

  Definition slot_input_cache (input : SlotCertifiedInput) : Cache :=
    install_slot_cache (slot_input_construction input).

  Theorem slot_input_cache_sound :
    forall input, cache_sound (slot_input_cache input) (slot_input_state input).
  Proof.
    intros input object rest result Hstack Hversion Hmemory.
    simpl in Hstack.
    injection Hstack as Hobject Hrest.
    subst object rest.
    apply guarded_slot_transition_preserves_installed_route.
    exact Hversion.
  Qed.

  Definition trusted_slot_read (cache : Cache) (object : owner) : option nat :=
    owner_memory object (cached_offset cache).

  Definition deopt (s : State) : State := s.

  Definition specialized (cache : Cache) (s : State) : Outcome :=
    if guard cache s then
      match stack s with
      | VOwner object :: rest =>
          match trusted_slot_read cache object with
          | Some result => finish s rest result
          | None => raise_without_pop s EInternalInvariant
          end
      | _ => raise_without_pop s EInternalInvariant
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem guard_sufficient :
    forall cache s,
      guard cache s = true ->
      fast_path_precondition cache s.
  Proof.
    intros cache [stk pc pending trace] Hguard.
    destruct stk as [|v rest]; [discriminate|].
    destruct v as [object|result|]; try discriminate.
    simpl in Hguard.
    apply andb_true_iff in Hguard as [Hversion Hpresent].
    apply Nat.eqb_eq in Hversion.
    destruct (owner_memory object (cached_offset cache))
      as [result|] eqn:Hmemory; simpl in Hpresent; try discriminate.
    exists object, rest, result.
    repeat split; try assumption; reflexivity.
  Qed.

  Theorem guarded_refinement :
    forall cache s,
      cache_sound cache s ->
      guard cache s = true ->
      contextual_refinement (specialized cache s) (generic_load_attr s).
  Proof.
    intros cache s Hsound Hguard.
    destruct (guard_sufficient cache s Hguard)
      as (object & rest & result & Hstack & Hversion & Hmemory).
    pose proof (Hsound object rest result Hstack Hversion Hmemory) as Hlookup.
    unfold contextual_refinement, specialized.
    rewrite Hguard, Hstack.
    unfold trusted_slot_read.
    rewrite Hmemory.
    unfold generic_load_attr.
    rewrite Hstack, Hlookup, Hmemory.
    reflexivity.
  Qed.

  Theorem deopt_preservation :
    forall cache s,
      guard cache s = false ->
      contextual_refinement
        (generic_load_attr (deopt s)) (generic_load_attr s).
  Proof. reflexivity. Qed.

  Definition dispatch (cache : Cache) (s : State) : Outcome :=
    match specialized cache s with
    | Deoptimized s' => generic_load_attr s'
    | out => out
    end.

  Theorem dispatch_matches_generic :
    forall cache s,
      cache_sound cache s ->
      dispatch cache s = generic_load_attr s.
  Proof.
    intros cache s Hsound.
    destruct (guard cache s) eqn:Hguard.
    - unfold dispatch.
      pose proof (guarded_refinement cache s Hsound Hguard) as Heq.
      unfold contextual_refinement in Heq.
      rewrite Heq.
      unfold generic_load_attr.
      destruct (stack s) as [|v rest]; [reflexivity|].
      destruct v as [object|result|]; try reflexivity.
      destruct (owner_generic_behavior object)
        as [offset|result|result|]; try reflexivity.
      destruct (owner_memory object offset); reflexivity.
    - unfold dispatch, specialized.
      rewrite Hguard.
      reflexivity.
  Qed.

  (** A concrete unsoundness witness: a numeric type-version match alone does
      not rule out descriptor execution. *)
  Definition unsound_owner : owner :=
    {| owner_type_version := 7;
       owner_memory := fun offset => if Nat.eqb offset 3 then Some 11 else None;
       owner_generic_behavior := LookupDescriptor 29 |}.

  Definition unsound_state : State :=
    {| stack := [VOwner unsound_owner]; ip := 0; exc := None; events := [] |}.

  Definition unsound_cache : Cache :=
    {| expected_type_version := 7; cached_offset := 3 |}.

  Example version_and_nonnull_without_layout_contract_is_unsound :
    guard unsound_cache unsound_state = true /\
    specialized unsound_cache unsound_state <>
      generic_load_attr unsound_state.
  Proof. split; cbv; congruence. Qed.
End CPythonLoadAttrSlot.

Print Assumptions CPythonLoadAttrSlot.guard_sufficient.
Print Assumptions CPythonLoadAttrSlot.guarded_refinement.
Print Assumptions CPythonLoadAttrSlot.deopt_preservation.
Print Assumptions CPythonLoadAttrSlot.dispatch_matches_generic.
Print Assumptions
  CPythonLoadAttrSlot.guarded_slot_transition_preserves_installed_route.
Print Assumptions CPythonLoadAttrSlot.slot_input_cache_sound.
Print Assumptions
  CPythonLoadAttrSlot.version_and_nonnull_without_layout_contract_is_unsound.
