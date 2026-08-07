From Stdlib Require Import Arith.
From CRIS.cpython_load_attr Require Import LoadAttrInstanceValue.

(** A proof-oriented model of the cache-producing side of
    [specialize_dict_access_inline] in CPython's [Python/specialize.c].

    The C producer stores the type version and the byte offset of the inline
    value.  Descriptor analysis and type-version invalidation must guarantee
    that any later object passing that version guard still performs ordinary
    instance lookup at the same offset.  That cross-file fact is the explicit
    trusted hybrid contract below; the final per-state [cache_sound] property
    is derived rather than supplied directly by a caller. *)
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

  (** Trusted contract for the combination of [analyze_descriptor_load],
      shared inline-key layout, and recursive [tp_version_tag] invalidation.
      It deliberately speaks about lookup routing, not about the final result
      of the specialized opcode. *)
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

  Record CertifiedInput : Type := {
    input_construction : InlineCacheConstruction;
    input_state : State;
    input_type_version_layout :
      type_version_layout_contract input_construction;
  }.

  Definition input_cache (input : CertifiedInput) : Cache :=
    install_inline_cache (input_construction input).

  Theorem input_cache_sound :
    forall input, cache_sound (input_cache input) (input_state input).
  Proof.
    intros input.
    apply installed_cache_sound.
    exact (input_type_version_layout input).
  Qed.
End CPythonLoadAttrCache.

Print Assumptions CPythonLoadAttrCache.installed_cache_sound.
Print Assumptions CPythonLoadAttrCache.input_cache_sound.
