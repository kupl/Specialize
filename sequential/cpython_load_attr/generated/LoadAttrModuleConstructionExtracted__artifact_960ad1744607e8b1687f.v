(** Generated from one source-isolated versioned LOAD_ATTR route.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import LoadAttrModule.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrModuleConstructionExtracted__artifact_960ad1744607e8b1687f.
  Import CPythonLoadAttrModule.
  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_line : nat := 412.
  Definition install_line : nat := 444.
  Definition source_protocol : string := "module-lazy-value-rejection".

  Record ModuleInstalledInput : Type := {
    module_installed_keys_version : nat;
    module_installed_index : nat;
    module_installed_state : State;
    module_installed_version_nonzero : module_installed_keys_version <> 0;
    module_installed_routing :
      routing_contract
        {| expected_keys_version := module_installed_keys_version;
           cached_index := module_installed_index |} module_installed_state;
    module_installed_index_contract :
      keys_version_index_contract
        {| expected_keys_version := module_installed_keys_version;
           cached_index := module_installed_index |} module_installed_state;
    module_installed_dict_uniqueness : dict_uniqueness module_installed_state;
  }.

  Definition module_installed_cache (input : ModuleInstalledInput) : Cache :=
    {| expected_keys_version := module_installed_keys_version input;
       cached_index := module_installed_index input |}.

  Theorem module_installed_cache_sound :
    forall input,
      cache_sound (module_installed_cache input) (module_installed_state input).
  Proof.
    intros input. split.
    - exact (module_installed_routing input).
    - split.
      + exact (module_installed_index_contract input).
      + exact (module_installed_dict_uniqueness input).
  Qed.

  Definition remaining_trusted_contracts : list string :=
    ["descriptor-classification+type-version-invalidation"; "inline-values-routing+offset+shared-keys-stability"; "object-slot-offset+raw-pointer-read"; "managed-dict-routing+hint-revalidation"; "module-getattro+dict-keys-version-index-invalidation"].
End LoadAttrModuleConstructionExtracted__artifact_960ad1744607e8b1687f.

Print Assumptions LoadAttrModuleConstructionExtracted__artifact_960ad1744607e8b1687f.module_installed_cache_sound.
