(** Generated from CPython's source-isolated property route.
    This protocol caches no function version and rechecks live code shape.
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition layout_source : string := "Include/internal/pycore_code.h".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

  Definition property_descriptor_case : string :=
    "PROPERTY".
  Definition property_construction_line : nat :=
    1180.
  Definition property_install_line : nat :=
    1215.
  Definition property_failure_checks : list string :=
    ["fget == NULL"; "! Py_IS_TYPE ( fget , & PyFunction_Type )"; "! function_check_args ( fget , 1 , LOAD_ATTR )"; "oparg & 1"; "_PyInterpreterState_GET ( ) -> eval_frame"; "! _PyObject_HasDeferredRefcount ( fget )"].
  Definition property_cache_offsets : list nat :=
    [1; 5].
  Definition property_cache_sizes : list nat :=
    [2; 4].
  Definition property_layout_fields : list string :=
    ["type_version"; "descr"].
  Definition property_written_values : list string :=
    ["tp_version"; "fget"].
  Definition property_execution_names : list string :=
    ["type_version"; "fget"].
  Definition property_source_protocol : string := "property-live-code-shape-tier1".

  Definition Input : Type := PropertyCodeShapeInstalledInput.
  Definition installed_state (input : Input) : State :=
    property_installed_state input.
  Definition installed_cache (input : Input) : PropertyCodeShapeCache :=
    property_installed_cache input.

  Theorem input_installed_cache_sound :
    forall input,
      property_code_shape_cache_sound
        (installed_cache input) (installed_state input).
  Proof. apply property_input_cache_sound. Qed.
End LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.

Print Assumptions LoadAttrPropertyConstructionExtracted__artifact_e9384e63a375bc2f0d85.input_installed_cache_sound.
