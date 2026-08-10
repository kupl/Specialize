(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.16.0a0 (998b89020456db591be41e6529b04f4bc8c8181f). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueConstructionExtracted__artifact_09f0e86e08aa373c2dd2.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "998b89020456db591be41e6529b04f4bc8c8181f".
  Definition construction_line : nat := 633.
  Definition install_line : nat := 658.

  Record InlineInstalledInput : Type := {
    inline_installed_construction : InlineCacheConstruction;
    inline_installed_state : State;
    inline_installed_layout_contract :
      type_version_layout_contract inline_installed_construction;
  }.

  Definition inline_installed_cache (input : InlineInstalledInput) : Cache :=
    install_inline_cache (inline_installed_construction input).

  Theorem inline_installed_cache_sound :
    forall input s,
      cache_sound (inline_installed_cache input) s.
  Proof.
    intros input s. apply installed_cache_sound.
    exact (inline_installed_layout_contract input).
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrInstanceValueConstructionExtracted__artifact_09f0e86e08aa373c2dd2.

Print Assumptions LoadAttrInstanceValueConstructionExtracted__artifact_09f0e86e08aa373c2dd2.inline_installed_cache_sound.
