(** Generated from one source-isolated callable LOAD_ATTR route.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.
From CRIS.cpython_load_attr_callable.generated Require Import
  LoadAttrVersionInvalidationExtracted__artifact_3256bef2b7522d4ee8c4.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrGetAttributeConstructionExtracted__artifact_3256bef2b7522d4ee8c4.
  Import CPythonLoadAttrCallable LoadAttrVersionInvalidationExtracted__artifact_3256bef2b7522d4ee8c4.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition construction_source : string :=
    "Python/specialize.c".
  Definition layout_source : string := "Include/internal/pycore_code.h".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.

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
  Definition getattribute_source_protocol : string := "getattribute-function-version-macro".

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

  Theorem input_installed_cache_sound :
    forall kind (input : InstalledInput kind),
      callable_cache_sound kind (installed_cache input)
        (installed_state input).
  Proof.
    intros kind input.
    apply source_installed_cache_sound.
    exact (installed_invalidation_contract input).
  Qed.
End LoadAttrGetAttributeConstructionExtracted__artifact_3256bef2b7522d4ee8c4.

Print Assumptions LoadAttrGetAttributeConstructionExtracted__artifact_3256bef2b7522d4ee8c4.source_descriptor_case_sound.
Print Assumptions LoadAttrGetAttributeConstructionExtracted__artifact_3256bef2b7522d4ee8c4.source_installed_cache_sound.
Print Assumptions LoadAttrGetAttributeConstructionExtracted__artifact_3256bef2b7522d4ee8c4.input_installed_cache_sound.
