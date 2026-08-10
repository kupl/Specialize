(** Generated from [_Py_Specialize_StoreSubscr],
    [_STORE_SUBSCR], [_STORE_SUBSCR_LIST_INT], and [_STORE_SUBSCR_DICT] in CPython
    3.16.0a0 (8ed1479619a3487af72a7c44bf61c9711370d4da). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.

Module StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72.
  Import CPythonStoreSubscr.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".
  Definition installation_source_file : string :=
    "Python/specialize.c".
  Definition installation_function : string :=
    "_Py_Specialize_StoreSubscr".
  Definition generic_source_file : string :=
    "Python/bytecodes.c".
  Definition generic_op : string := "_STORE_SUBSCR".
  Definition generic_op_line : nat := 1405.
  Definition generic_setitem_line : nat := 1407.
  Definition generic_decref_line : nat := 1408.
  Definition generic_error_line : nat := 1409.

  Definition list_install_line : nat := 1596.
  Definition list_branch_conditions : list string :=
    ["container_type == & PyList_Type"; "PyLong_CheckExact ( sub )"; "_PyLong_IsNonNegativeCompact ( ( PyLongObject * ) sub ) && ( ( PyLongObject * ) sub ) -> long_value . ob_digit [ 0 ] < ( size_t ) PyList_GET_SIZE ( container )"].
  Definition list_branch_directions : list bool :=
    [true; true; true].
  Definition list_fast_line : nat := 1417.

  Definition dict_install_line : nat := 1619.
  Definition dict_branch_conditions : list string :=
    ["container_type -> tp_as_mapping != NULL && container_type -> tp_as_mapping -> mp_ass_subscript == _PyDict_StoreSubscript"].
  Definition dict_branch_directions : list bool :=
    [true].
  Definition dict_fast_line : nat := 1452.

  Inductive SuccessfulSourcePath : StoreSubscrKind -> Prop :=
  | source_list_int_path : SuccessfulSourcePath StoreListInt
  | source_dict_path : SuccessfulSourcePath StoreDict.

  Record InstalledInput (kind : StoreSubscrKind) : Type := {
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact I. Qed.

  (** Emitted only after checking the installer paths, generic
      [PyObject_SetItem]/cleanup/error order, the list lock/bounds/direct
      replacement path, and the dict helper's preserved error path. *)
  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_store_subscr kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_store_subscr kind (installed_state kind input))
        (generic_store_subscr (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply store_subscr_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72.

Print Assumptions
  StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72.source_installation_sound.
Print Assumptions
  StoreSubscrConstructionExtracted__artifact_16ebed7357bf46e42e72.source_generic_step_sound.
