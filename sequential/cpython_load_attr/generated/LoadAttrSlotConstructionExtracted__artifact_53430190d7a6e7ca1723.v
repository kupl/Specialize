(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrSlotConstructionExtracted__artifact_53430190d7a6e7ca1723.
  Import CPythonLoadAttrSlot.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition object_slot_line : nat := 864.
  Definition dunder_class_line : nat := 892.
  Definition source_protocol : string :=
    "object-slot-after-items+audit".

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
End LoadAttrSlotConstructionExtracted__artifact_53430190d7a6e7ca1723.

Print Assumptions LoadAttrSlotConstructionExtracted__artifact_53430190d7a6e7ca1723.installed_cache_sound.
