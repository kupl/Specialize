(** Generated from CPython type/function invalidation sources.
    3.16.0a0 (cd98657f0a8767e44c1db40dadedb5e278f7bdac).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrVersionInvalidationExtracted__artifact_c5e73cd8ac934aadcf42.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "cd98657f0a8767e44c1db40dadedb5e278f7bdac".
  Definition type_source : string := "Objects/typeobject.c".
  Definition type_invalidator : string :=
    "_PyType_Modified_Unlocked".
  Definition recursive_invalidation_lines : list nat :=
    [1134].
  Definition type_version_clear_lines : list nat :=
    [1161].
  Definition lookup_version_return_lines : list nat :=
    [6182; 6223].

  Definition function_source : string :=
    "Objects/funcobject.c".
  Definition function_clearer : string :=
    "func_clear_version".
  Definition function_clear_line : nat :=
    349.
  Definition versioned_mutators : list string :=
    ["PyFunction_SetDefaults"; "PyFunction_SetVectorcall"; "PyFunction_SetKwDefaults"; "PyFunction_SetClosure"; "func_set_code"; "func_set_defaults"; "func_set_kwdefaults"; "func_clear"].
  Definition versioned_mutator_clear_lines : list nat :=
    [441; 455; 491; 530; 700; 852; 900; 1184].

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
End LoadAttrVersionInvalidationExtracted__artifact_c5e73cd8ac934aadcf42.

Print Assumptions
  LoadAttrVersionInvalidationExtracted__artifact_c5e73cd8ac934aadcf42.remaining_boundary_is_explicit.
