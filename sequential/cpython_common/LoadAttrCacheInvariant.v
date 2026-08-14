From Stdlib Require Import Bool Arith.

(** The LOAD_ATTR cache invariant deliberately stops before outcome
    equivalence.  It records only facts established by installation and
    protected by a version/layout protocol. *)
Module LoadAttrCacheInvariant.
  Inductive Classification : Type :=
  | CMethod | CProperty | CObjectSlot | CNonDescriptor
  | CAbsent | CGetattribute | CClass.

  Inductive LocationOrigin : Type :=
  | FromNameLookup | FromDescriptor | FromSlotOffset | FromModuleDict.

  Record InstallerInput : Type := {
    captured_classification : Classification;
    sampled_version : nat;
    resolved_location : nat;
    location_origin : LocationOrigin;
    classification_source_checked : bool;
    classification_source_evidence :
      classification_source_checked = true;
    layout_source_checked : bool;
    layout_source_evidence : layout_source_checked = true;
  }.

  Record Cache : Type := {
    cached_classification : Classification;
    cached_version : nat;
    cached_location : nat;
    cached_location_origin : LocationOrigin;
  }.

  Definition install (input : InstallerInput) : Cache :=
    {| cached_classification := captured_classification input;
       cached_version := sampled_version input;
       cached_location := resolved_location input;
       cached_location_origin := location_origin input |}.

  Record MinimalInvariant (input : InstallerInput) (cache : Cache) : Prop := {
    version_snapshot : cached_version cache = sampled_version input;
    name_or_descriptor_location :
      cached_location cache = resolved_location input /\
      cached_location_origin cache = location_origin input;
    layout_validated : layout_source_checked input = true;
    classification_consumed :
      cached_classification cache = captured_classification input /\
      classification_source_checked input = true;
  }.

  Theorem installer_establishes_minimal_invariant : forall input,
    MinimalInvariant input (install input).
  Proof.
    intros input. constructor; simpl.
    - reflexivity.
    - split; reflexivity.
    - exact (layout_source_evidence input).
    - split; [reflexivity | exact (classification_source_evidence input)].
  Qed.

  Inductive MutationEvidence : Type :=
  | RelationPreserved
  | ValueOnlyRelationPreserved
  | SharedKeysAppendRelationPreserved
  | ExactNameRelationRevalidated
  | CachedSlotInvalidated
  | TypeVersionCleared
  | RecursiveSubclassVersionCleared
  | KeysVersionCleared
  | InlineLayoutInvalidated.

  Record RuntimeValidity : Type := {
    runtime_version_matches : bool;
    runtime_layout_valid : bool;
    runtime_location_present : bool;
    runtime_route_matches : bool;
  }.

  Definition mutation_outcome (evidence : MutationEvidence)
      : RuntimeValidity :=
    match evidence with
    | RelationPreserved
    | ValueOnlyRelationPreserved
    | SharedKeysAppendRelationPreserved
    | ExactNameRelationRevalidated =>
        {| runtime_version_matches := true;
           runtime_layout_valid := true;
           runtime_location_present := true;
           runtime_route_matches := true |}
    | CachedSlotInvalidated =>
        {| runtime_version_matches := true;
           runtime_layout_valid := true;
           runtime_location_present := false;
           runtime_route_matches := false |}
    | TypeVersionCleared
    | RecursiveSubclassVersionCleared
    | KeysVersionCleared =>
        {| runtime_version_matches := false;
           runtime_layout_valid := true;
           runtime_location_present := true;
           runtime_route_matches := false |}
    | InlineLayoutInvalidated =>
        {| runtime_version_matches := true;
           runtime_layout_valid := false;
           runtime_location_present := true;
           runtime_route_matches := false |}
    end.

  Definition runtime_guard (validity : RuntimeValidity) : bool :=
    runtime_version_matches validity &&
    (runtime_layout_valid validity && runtime_location_present validity).

  Definition mutation_safe (evidence : MutationEvidence) : Prop :=
    runtime_guard (mutation_outcome evidence) = true ->
    runtime_route_matches (mutation_outcome evidence) = true.

  Theorem covered_mutation_preserves_or_invalidates : forall evidence,
    mutation_safe evidence.
  Proof.
    intros evidence Hguard.
    destruct evidence; simpl in Hguard |- *; try reflexivity; discriminate.
  Qed.

  Theorem guarded_mutation_preserves_installed_route : forall evidence,
    runtime_guard (mutation_outcome evidence) = true ->
    runtime_route_matches (mutation_outcome evidence) = true.
  Proof. apply covered_mutation_preserves_or_invalidates. Qed.

  (** Generic lookup equivalence is intentionally not a field of
      [MinimalInvariant].  It remains a separate semantic action contract. *)
End LoadAttrCacheInvariant.

Print Assumptions LoadAttrCacheInvariant.installer_establishes_minimal_invariant.
Print Assumptions LoadAttrCacheInvariant.covered_mutation_preserves_or_invalidates.
Print Assumptions LoadAttrCacheInvariant.guarded_mutation_preserves_installed_route.
