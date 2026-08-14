(** Generated from CPython type/function invalidation sources.
    3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrVersionInvalidationExtracted__artifact_daee8a32040139010c6d.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition type_source : string := "Objects/typeobject.c".
  Definition type_invalidator : string :=
    "type_modified_unlocked".
  Definition recursive_invalidation_lines : list nat :=
    [1165].
  Definition type_version_clear_lines : list nat :=
    [1190].
  Definition lookup_version_return_lines : list nat :=
    [5888; 5949].

  Definition function_source : string :=
    "Objects/funcobject.c".
  Definition function_clearer : string :=
    "func_clear_version".
  Definition function_clear_line : nat :=
    340.
  Definition versioned_mutators : list string :=
    ["PyFunction_SetDefaults"; "PyFunction_SetVectorcall"; "PyFunction_SetKwDefaults"; "PyFunction_SetClosure"; "func_set_code"; "func_set_defaults"; "func_set_kwdefaults"].
  Definition versioned_mutator_clear_lines : list nat :=
    [470; 479; 512; 545; 704; 790; 833].

  (** Source inspection proves where invalidation is implemented and guarded.
      Turning those C mechanisms into semantic stability is deliberately the
      one remaining hybrid premise. *)
  Definition remaining_invalidation_contract kind
      (construction : CallableConstruction kind) : Prop :=
    type_version_invalidation_contract kind construction
      (canonical_descriptor_analysis kind construction).

  Theorem remaining_boundary_is_explicit :
    forall kind (construction : CallableConstruction kind),
      remaining_invalidation_contract kind construction ->
      type_version_invalidation_contract kind construction
        (canonical_descriptor_analysis kind construction).
  Proof. auto. Qed.
End LoadAttrVersionInvalidationExtracted__artifact_daee8a32040139010c6d.

Print Assumptions
  LoadAttrVersionInvalidationExtracted__artifact_daee8a32040139010c6d.remaining_boundary_is_explicit.
