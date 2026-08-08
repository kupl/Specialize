(** Generated from CPython cache construction and execution IR.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrVersionInvalidationExtracted.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrCallableConstructionExtracted.
  Import CPythonLoadAttrCallable LoadAttrVersionInvalidationExtracted.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition layout_source : string := "Include/internal/pycore_code.h".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

  Definition property_descriptor_case : string :=
    "PROPERTY".
  Definition property_construction_line : nat :=
    821.
  Definition property_install_line : nat :=
    861.
  Definition property_failure_checks : list string :=
    ["fget == NULL"; "! Py_IS_TYPE ( fget , & PyFunction_Type )"; "! function_check_args ( fget , 1 , LOAD_ATTR )"; "oparg & 1"; "! _PyInterpreterState_IsSpecializationEnabled ( _PyInterpreterState_GET ( ) )"; "! _PyObject_HasDeferredRefcount ( fget )"; "func_version == 0"].
  Definition property_cache_offsets : list nat :=
    [1; 3; 5].
  Definition property_cache_sizes : list nat :=
    [2; 2; 4].
  Definition property_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition property_written_values : list string :=
    ["tp_version"; "func_version"; "fget"].
  Definition property_execution_names : list string :=
    ["type_version"; "func_version"; "fget"].
  Definition property_source_protocol : string :=
    "property-function-version-macro".

  Definition getattribute_descriptor_case : string :=
    "GETATTRIBUTE_IS_PYTHON_FUNCTION".
  Definition getattribute_construction_line : nat :=
    910.
  Definition getattribute_install_line : nat :=
    940.
  Definition getattribute_failure_checks : list string :=
    ["! function_check_args ( descr , 2 , LOAD_ATTR )"; "oparg & 1"; "version == 0"; "! _PyInterpreterState_IsSpecializationEnabled ( _PyInterpreterState_GET ( ) )"; "! _PyObject_HasDeferredRefcount ( descr )"].
  Definition getattribute_cache_offsets : list nat :=
    [1; 3; 5].
  Definition getattribute_cache_sizes : list nat :=
    [2; 2; 4].
  Definition getattribute_layout_fields : list string :=
    ["type_version"; "keys_version"; "descr"].
  Definition getattribute_written_values : list string :=
    ["tp_version"; "version"; "descr"].
  Definition getattribute_execution_names : list string :=
    ["type_version"; "func_version"; "getattribute"].
  Definition getattribute_source_protocol : string :=
    "getattribute-function-version-macro".

  (** The extractor has checked the descriptor switch case and that the C
      producer writes exactly the three physical fields consumed by the
      bytecode guards.  The canonical analysis therefore encodes descriptor
      classification; only type-version invalidation remains a premise. *)
  Definition source_descriptor_analysis kind
      (construction : CallableConstruction kind)
      : DescriptorAnalysis kind construction :=
    canonical_descriptor_analysis kind construction.

  Definition source_invalidation_contract kind
      (construction : CallableConstruction kind) : Prop :=
    remaining_invalidation_contract kind construction.

  Record InstalledInput (kind : call_kind) : Type := {
    installed_construction : CallableConstruction kind;
    installed_state : State;
    installed_invalidation_contract :
      source_invalidation_contract kind installed_construction;
  }.

  Arguments installed_construction {kind} _.
  Arguments installed_state {kind} _.
  Arguments installed_invalidation_contract {kind} _.

  Definition installed_cache {kind} (input : InstalledInput kind) : Cache :=
    install_callable_cache (installed_construction input).

  Theorem source_descriptor_case_sound :
    forall kind (construction : CallableConstruction kind),
      analyzed_behavior kind construction
        (source_descriptor_analysis kind construction) =
      behavior_for kind (captured_function kind construction).
  Proof. reflexivity. Qed.

  Theorem source_installed_cache_sound :
    forall kind (construction : CallableConstruction kind),
      source_invalidation_contract kind construction ->
      forall s,
        callable_cache_sound kind (install_callable_cache construction) s.
  Proof.
    intros kind construction Hinvalidation.
    apply (installed_callable_cache_sound kind construction
      (source_descriptor_analysis kind construction)).
    apply remaining_boundary_is_explicit.
    exact Hinvalidation.
  Qed.
End LoadAttrCallableConstructionExtracted.

Print Assumptions
  LoadAttrCallableConstructionExtracted.source_descriptor_case_sound.
Print Assumptions
  LoadAttrCallableConstructionExtracted.source_installed_cache_sound.
