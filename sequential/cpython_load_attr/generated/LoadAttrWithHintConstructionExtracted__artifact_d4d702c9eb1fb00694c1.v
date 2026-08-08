(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrWithHintConstructionExtracted__artifact_d4d702c9eb1fb00694c1.
  Import CPythonLoadAttrWithHint.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_line : nat := 663.
  Definition install_line : nat := 690.

  Record HintInstalledInput : Type := {
    hint_installed_type_version : nat;
    hint_installed_index : nat;
    hint_installed_state : State;
    hint_installed_version_nonzero : hint_installed_type_version <> 0;
    hint_installed_routing :
      routing_contract
        {| expected_type_version := hint_installed_type_version;
           cached_hint := hint_installed_index |} hint_installed_state;
    hint_installed_dict_uniqueness : dict_uniqueness hint_installed_state;
  }.

  Definition hint_installed_cache (input : HintInstalledInput) : Cache :=
    {| expected_type_version := hint_installed_type_version input;
       cached_hint := hint_installed_index input |}.

  Theorem hint_installed_cache_sound :
    forall input,
      cache_sound (hint_installed_cache input) (hint_installed_state input).
  Proof.
    intros input. split.
    - exact (hint_installed_routing input).
    - exact (hint_installed_dict_uniqueness input).
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrWithHintConstructionExtracted__artifact_d4d702c9eb1fb00694c1.

Print Assumptions LoadAttrWithHintConstructionExtracted__artifact_d4d702c9eb1fb00694c1.hint_installed_cache_sound.
