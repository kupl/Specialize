From Stdlib Require Import Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

(** A proof-oriented model of the cache-producing side of
    [specialize_dict_access_inline] in CPython's [Python/specialize.c].

    The C producer stores the type version and byte offset of the inline value.
    The unrestricted theorem exposes the descriptor/layout relationship as a
    named hybrid contract for arbitrary external states. Source-installed
    certificates do not ask the caller for that contract: they construct the
    runtime owner from an installer snapshot and a source-classified
    relation-preserving, slot-invalidating, version-invalidating, or
    layout-invalidating transition, then derive the final per-state
    [cache_sound] property. *)
Module CPythonLoadAttrCache.
  Import CPythonLoadAttr.

  Inductive instance_lookup_classification : Type :=
  | NonOverriding
  | NonDescriptor
  | Absent.

  Record InlineCacheConstruction : Type := {
    captured_type_version : nat;
    captured_offset : nat;
    captured_classification : instance_lookup_classification;
    captured_version_nonzero : captured_type_version <> 0;
  }.

  (** Logical counterpart of
      [cache->index = offset; write_u32(cache->version, tp_version)]. *)
  Definition install_inline_cache (construction : InlineCacheConstruction)
      : Cache :=
    {| expected_type_version := captured_type_version construction;
       cached_offset := captured_offset construction |}.

  (** The unrestricted hand-model theorem remains useful for arbitrary
      externally supplied states.  Source-installed certificates do not use
      this premise; they use [CertifiedInput] and the transition theorem below. *)
  Definition type_version_layout_contract
      (construction : InlineCacheConstruction) : Prop :=
    forall object,
      owner_type_version object = captured_type_version construction ->
      owner_generic_behavior object =
        LookupDirect (captured_offset construction).

  Theorem installed_cache_sound :
    forall construction,
      type_version_layout_contract construction ->
      forall s, cache_sound (install_inline_cache construction) s.
  Proof.
    intros construction Hcontract s object rest result
      Hstack Hversion Hvalid Hslot.
    apply Nat.eqb_eq in Hversion.
    apply Hcontract.
    exact Hversion.
  Qed.

  (** Source-classified mutation summaries.  The GIL-sequential extractor
      proves that every relevant write is represented by one of these cases:
      it either preserves the installed name-to-location relation, clears the
      guarded version, or clears inline-layout validity. *)
  Inductive MutationTransition : Type :=
  | NoRelevantMutation
  | ValueOnlyRelationPreserved
  | SharedKeysAppendRelationPreserved
  | ExactNameRelationRevalidated
  | CachedSlotInvalidated (post_route : lookup_behavior)
  | TypeVersionInvalidated (post_route : lookup_behavior)
  | RecursiveSubclassVersionInvalidated (post_route : lookup_behavior)
  | InlineLayoutInvalidated (post_route : lookup_behavior).

  Definition transition_version
      (construction : InlineCacheConstruction)
      (transition : MutationTransition) : nat :=
    match transition with
    | TypeVersionInvalidated _
    | RecursiveSubclassVersionInvalidated _ => 0
    | _ => captured_type_version construction
    end.

  Definition transition_layout_valid
      (transition : MutationTransition) : bool :=
    match transition with
    | InlineLayoutInvalidated _ => false
    | _ => true
    end.

  Definition transition_route
      (construction : InlineCacheConstruction)
      (transition : MutationTransition) : lookup_behavior :=
    match transition with
    | CachedSlotInvalidated route
    | TypeVersionInvalidated route
    | RecursiveSubclassVersionInvalidated route
    | InlineLayoutInvalidated route => route
    | _ => LookupDirect (captured_offset construction)
    end.

  Definition transition_slots
      (construction : InlineCacheConstruction)
      (transition : MutationTransition)
      (slots : nat -> option nat) : nat -> option nat :=
    match transition with
    | CachedSlotInvalidated _ =>
        fun index =>
          if Nat.eqb index (captured_offset construction) then None
          else slots index
    | _ => slots
    end.

  Definition protocol_owner
      (construction : InlineCacheConstruction)
      (transition : MutationTransition)
      (slots : nat -> option nat) : owner :=
    {| owner_type_version := transition_version construction transition;
       owner_inline_values_valid := transition_layout_valid transition;
       owner_slot := transition_slots construction transition slots;
       owner_generic_behavior := transition_route construction transition |}.

  Theorem guarded_transition_preserves_installed_route :
    forall construction transition slots,
      owner_type_version (protocol_owner construction transition slots) =
        captured_type_version construction ->
      owner_inline_values_valid
        (protocol_owner construction transition slots) = true ->
      forall result,
      owner_slot (protocol_owner construction transition slots)
        (captured_offset construction) = Some result ->
      owner_generic_behavior (protocol_owner construction transition slots) =
        LookupDirect (captured_offset construction).
  Proof.
    intros construction transition slots Hversion Hvalid result Hslot.
    destruct transition; simpl in Hversion, Hvalid, Hslot |- *; try reflexivity.
    - rewrite Nat.eqb_refl in Hslot. discriminate Hslot.
    - exfalso. apply (captured_version_nonzero construction).
      symmetry. exact Hversion.
    - exfalso. apply (captured_version_nonzero construction).
      symmetry. exact Hversion.
    - discriminate Hvalid.
  Qed.

  (** Unlike the old input record, this record contains no routing theorem.
      Its state is computed from an installer snapshot and a mutation class.
      The remaining fields are ordinary runtime data, not semantic premises. *)
  Record CertifiedInput : Type := {
    input_construction : InlineCacheConstruction;
    input_transition : MutationTransition;
    input_slots : nat -> option nat;
    input_rest : list value;
    input_ip : nat;
    input_exception : option exception;
    input_events : list event;
  }.

  Definition input_owner (input : CertifiedInput) : owner :=
    protocol_owner
      (input_construction input) (input_transition input) (input_slots input).

  Definition input_state (input : CertifiedInput) : State :=
    {| stack := VOwner (input_owner input) :: input_rest input;
       ip := input_ip input;
       exc := input_exception input;
       events := input_events input |}.

  Definition input_cache (input : CertifiedInput) : Cache :=
    install_inline_cache (input_construction input).

  Theorem input_cache_sound :
    forall input, cache_sound (input_cache input) (input_state input).
  Proof.
    intros input object rest result Hstack Hversion Hvalid Hslot.
    simpl in Hstack.
    injection Hstack as Hobject Hrest.
    subst object rest.
    eapply guarded_transition_preserves_installed_route.
    - apply Nat.eqb_eq. exact Hversion.
    - exact Hvalid.
    - exact Hslot.
  Qed.
End CPythonLoadAttrCache.

Print Assumptions CPythonLoadAttrCache.installed_cache_sound.
Print Assumptions CPythonLoadAttrCache.guarded_transition_preserves_installed_route.
Print Assumptions CPythonLoadAttrCache.input_cache_sound.
