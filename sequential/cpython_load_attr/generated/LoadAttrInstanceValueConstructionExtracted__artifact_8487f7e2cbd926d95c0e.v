(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueConstructionExtracted__artifact_8487f7e2cbd926d95c0e.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition construction_line : nat := 633.
  Definition install_line : nat := 658.

  Definition InlineInstalledInput : Type := CertifiedInput.

  Definition inline_installed_construction
      (input : InlineInstalledInput) : InlineCacheConstruction :=
    input_construction input.

  Definition inline_installed_state
      (input : InlineInstalledInput) : State :=
    input_state input.

  Definition inline_installed_cache (input : InlineInstalledInput) : Cache :=
    input_cache input.

  Theorem inline_installed_cache_sound :
    forall input,
      cache_sound (inline_installed_cache input) (inline_installed_state input).
  Proof.
    apply input_cache_sound.
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrInstanceValueConstructionExtracted__artifact_8487f7e2cbd926d95c0e.

Print Assumptions LoadAttrInstanceValueConstructionExtracted__artifact_8487f7e2cbd926d95c0e.inline_installed_cache_sound.
