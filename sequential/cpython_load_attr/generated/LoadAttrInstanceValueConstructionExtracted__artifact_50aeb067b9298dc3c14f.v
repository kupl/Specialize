(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrInstanceValueConstructionExtracted__artifact_50aeb067b9298dc3c14f.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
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
End LoadAttrInstanceValueConstructionExtracted__artifact_50aeb067b9298dc3c14f.

Print Assumptions LoadAttrInstanceValueConstructionExtracted__artifact_50aeb067b9298dc3c14f.inline_installed_cache_sound.
