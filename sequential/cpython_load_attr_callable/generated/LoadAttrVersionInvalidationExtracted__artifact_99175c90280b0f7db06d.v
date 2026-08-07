(** Generated from CPython type/function invalidation sources.
    3.15.0rc1+dev (f20b504b17d1b35a1404b80ff3578dc9e4762660).  Do not edit. *)
From Stdlib Require Import List String.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrVersionInvalidationExtracted__artifact_99175c90280b0f7db06d.
  Import CPythonLoadAttrCallable.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "f20b504b17d1b35a1404b80ff3578dc9e4762660".
  Definition type_source : string := "Objects/typeobject.c".
  Definition type_invalidator : string :=
    "type_modified_unlocked".
  Definition recursive_invalidation_lines : list nat :=
    [1206].
  Definition type_version_clear_lines : list nat :=
    [1233].
  Definition lookup_version_return_lines : list nat :=
    [6324; 6385].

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
End LoadAttrVersionInvalidationExtracted__artifact_99175c90280b0f7db06d.

Print Assumptions
  LoadAttrVersionInvalidationExtracted__artifact_99175c90280b0f7db06d.remaining_boundary_is_explicit.
