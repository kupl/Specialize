(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueConstructionExtracted__artifact_07ffbdd0fc449816e3c9.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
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
End LoadAttrInstanceValueConstructionExtracted__artifact_07ffbdd0fc449816e3c9.

Print Assumptions LoadAttrInstanceValueConstructionExtracted__artifact_07ffbdd0fc449816e3c9.inline_installed_cache_sound.
