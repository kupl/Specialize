(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrSlotConstructionExtracted__artifact_de5228473d12ee2890c1.
  Import CPythonLoadAttrSlot.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition object_slot_line : nat := 864.
  Definition dunder_class_line : nat := 892.
  Definition source_protocol : string :=
    "object-slot-after-items+audit".

  Inductive source_slot_kind : Type := SourceObjectSlot | SourceDunderClass.

  Definition type_version_layout_contract (version offset : nat) : Prop :=
    forall object,
      owner_type_version object = version ->
      owner_generic_behavior object = LookupSlot offset.

  Record InstalledInput : Type := {
    installed_source_kind : source_slot_kind;
    installed_type_version : nat;
    installed_offset : nat;
    installed_state : State;
    installed_version_nonzero : installed_type_version <> 0;
    installed_layout_contract :
      type_version_layout_contract installed_type_version installed_offset;
  }.

  Definition installed_cache (input : InstalledInput) : Cache :=
    {| expected_type_version := installed_type_version input;
       cached_offset := installed_offset input |}.

  Theorem installed_cache_sound :
    forall input, cache_sound (installed_cache input) (installed_state input).
  Proof.
    intros input object rest result Hstack Hversion Hmemory.
    unfold installed_cache in Hversion |- *.
    apply (installed_layout_contract input object). exact Hversion.
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrSlotConstructionExtracted__artifact_de5228473d12ee2890c1.

Print Assumptions LoadAttrSlotConstructionExtracted__artifact_de5228473d12ee2890c1.installed_cache_sound.
