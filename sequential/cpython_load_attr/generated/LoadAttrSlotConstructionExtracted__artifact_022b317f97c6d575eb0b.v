(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrSlotConstructionExtracted__artifact_022b317f97c6d575eb0b.
  Import CPythonLoadAttrSlot.
  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition object_slot_line : nat := 1218.
  Definition dunder_class_line : nat := 1242.
  Definition source_protocol : string :=
    "object-slot-audit-only".

  Inductive source_slot_kind : Type := SourceObjectSlot | SourceDunderClass.

  Definition installed_source_kinds : list source_slot_kind :=
    [SourceObjectSlot; SourceDunderClass].

  Definition InstalledInput : Type := SlotCertifiedInput.

  Definition installed_construction (input : InstalledInput)
      : SlotCacheConstruction :=
    slot_input_construction input.

  Definition installed_type_version (input : InstalledInput) : nat :=
    captured_type_version (installed_construction input).

  Definition installed_offset (input : InstalledInput) : nat :=
    captured_offset (installed_construction input).

  Definition installed_state (input : InstalledInput) : State :=
    slot_input_state input.

  Definition installed_cache (input : InstalledInput) : Cache :=
    slot_input_cache input.

  Theorem installed_cache_sound :
    forall input, cache_sound (installed_cache input) (installed_state input).
  Proof.
    intros input.
    apply slot_input_cache_sound.
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrSlotConstructionExtracted__artifact_022b317f97c6d575eb0b.

Print Assumptions LoadAttrSlotConstructionExtracted__artifact_022b317f97c6d575eb0b.installed_cache_sound.
