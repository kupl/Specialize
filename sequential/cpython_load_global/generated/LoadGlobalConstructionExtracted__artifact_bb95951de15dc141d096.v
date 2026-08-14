(** Generated from CPython's LOAD_GLOBAL installer, cache layout,
    generic bytecode, and specialized execution IR in CPython
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module LoadGlobalConstructionExtracted__artifact_bb95951de15dc141d096.
  Import CPythonLoadGlobal.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_source_file : string :=
    "Python/specialize.c".
  Definition layout_source_file : string :=
    "Include/internal/pycore_code.h".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition construction_function : string :=
    "specialize_load_global_lock_held".
  Definition wrapper_function : string :=
    "_Py_Specialize_LoadGlobal".
  Definition cache_field_names : list string :=
    ["counter"; "module_keys_version"; "builtin_keys_version"; "index"].
  Definition cache_offsets : list nat :=
    [0; 1; 2; 3].
  Definition cache_sizes : list nat :=
    [1; 1; 1; 1].
  Definition cache_write_targets : list string :=
    ["LOAD_GLOBAL_BUILTIN"; "LOAD_GLOBAL_BUILTIN"; "LOAD_GLOBAL_BUILTIN"; "LOAD_GLOBAL_MODULE"; "LOAD_GLOBAL_MODULE"].
  Definition cache_write_fields : list string :=
    ["index"; "module_keys_version"; "builtin_keys_version"; "index"; "module_keys_version"].
  Definition cache_written_values : list string :=
    ["= ( uint16_t ) index"; "= ( uint16_t ) globals_version"; "= ( uint16_t ) builtins_version"; "= ( uint16_t ) index"; "= ( uint16_t ) keys_version"].
  Definition cache_writer_lines : list nat :=
    [1444; 1445; 1446; 1395; 1396].
  Definition cache_reader_uops : list string :=
    ["_GUARD_GLOBALS_VERSION"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_BUILTINS"; "_LOAD_GLOBAL_MODULE"; "_LOAD_GLOBAL_MODULE"].
  Definition cache_reader_names : list string :=
    ["version"; "version"; "index"; "version"; "index"].
  Definition cache_reader_offsets : list nat :=
    [1; 2; 3; 1; 3].
  Definition generic_op : string := "_LOAD_GLOBAL".
  Definition generic_op_line : nat := 2322.
  Definition generic_helper_line : nat := 2324.
  Definition generic_error_line : nat := 2326.
  Definition module_install_line : nat := 1397.
  Definition module_branch_conditions : list string :=
    ["! PyDict_CheckExact ( globals )"; "globals_keys -> dk_kind != DICT_KEYS_UNICODE"; "index == DKIX_ERROR"; "value != NULL && PyLazyImport_CheckExact ( value )"; "index != DKIX_EMPTY"; "index != ( uint16_t ) index"; "keys_version == 0"; "keys_version != ( uint16_t ) keys_version"].
  Definition module_branch_directions : list bool :=
    [false; false; false; false; true; false; false; false].
  Definition builtin_install_line : nat := 1447.
  Definition builtin_branch_conditions : list string :=
    ["! PyDict_CheckExact ( globals )"; "globals_keys -> dk_kind != DICT_KEYS_UNICODE"; "index == DKIX_ERROR"; "value != NULL && PyLazyImport_CheckExact ( value )"; "index != DKIX_EMPTY"; "! PyDict_CheckExact ( builtins )"; "builtin_keys -> dk_kind != DICT_KEYS_UNICODE"; "index == DKIX_ERROR"; "value != NULL && PyLazyImport_CheckExact ( value )"; "index != ( uint16_t ) index"; "globals_version == 0"; "globals_version != ( uint16_t ) globals_version"; "builtins_version == 0"; "builtins_version > UINT16_MAX"].
  Definition builtin_branch_directions : list bool :=
    [false; false; false; false; false; false; false; false; false; false; false; false; false; false].
  Definition remaining_trusted_contracts : list string :=
    ["a nonzero watched dictionary keys version changes whenever name-to-index routing or globals absence changes"; "the cached index selected at installation continues to denote the bytecode name while the corresponding keys version matches"; "the generic global-lookup boundary implements ordered globals-then-builtins lookup with the modeled NameError outcome"; "lazy-import resolution, reference ownership, allocation failure, free-threaded retry, tracing, profiling, Tier 2/JIT, and signals are outside the current profile"].

  Inductive SuccessfulSourcePath : LoadGlobalKind -> Prop :=
  | source_module_path : SuccessfulSourcePath LoadModule
  | source_builtin_path : SuccessfulSourcePath LoadBuiltin.

  (** [installed_cache_relation] is the explicit hybrid contract connecting
      the extracted C construction path to the mathematical dictionary model.
      In particular it carries name/index provenance, which numeric version
      equality alone cannot establish. *)
  Record InstalledInput (kind : LoadGlobalKind) : Type := {
    installed_cache : Cache;
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_cache_relation :
      installation_precondition kind installed_cache installed_state;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind
        (installed_cache kind input) (installed_state kind input).
  Proof. intros kind input. exact (installed_cache_relation kind input). Qed.

  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_load_global kind
        (installed_cache kind input) (installed_state kind input) = true ->
      contextual_refinement
        (specialized_load_global kind
          (installed_cache kind input) (installed_state kind input))
        (generic_load_global (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply load_global_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End LoadGlobalConstructionExtracted__artifact_bb95951de15dc141d096.

Print Assumptions
  LoadGlobalConstructionExtracted__artifact_bb95951de15dc141d096.source_installation_sound.
Print Assumptions
  LoadGlobalConstructionExtracted__artifact_bb95951de15dc141d096.source_generic_step_sound.
