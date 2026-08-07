from __future__ import annotations

from .store_subscr_construction import (
    DICT_TARGET,
    EXPECTED_PATHS,
    LIST_TARGET,
    StoreSubscrConstructionReport,
)


class StoreSubscrConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def generate_store_subscr_construction_rocq(
    report: StoreSubscrConstructionReport,
) -> str:
    if report.schema_version != 1:
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR installation targets changed"
        )
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise StoreSubscrConstructionCodegenError(
                f"{target} selector path changed"
            )
    generic = report.generic_store
    fast = report.fast_store
    if (
        generic.op != "_STORE_SUBSCR"
        or "PyObject_SetItem" not in generic.setitem_call
        or not generic.decref_precedes_error_check
        or fast.list_op != "_STORE_SUBSCR_LIST_INT"
        or "LOCK_OBJECT" not in fast.list_lock_guard
        or "FT_ATOMIC_STORE_PTR_RELEASE" not in fast.list_update
        or not fast.list_unlock_precedes_decref
        or fast.dict_op != "_STORE_SUBSCR_DICT"
        or "_PyDict_StoreSubscript" not in fast.dict_slot_assertion
        or "_PyDict_SetItem_Take2" not in fast.dict_update_call
        or not fast.dict_error_is_preserved
    ):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR generic/fast evidence changed"
        )

    list_path = paths[LIST_TARGET]
    dict_path = paths[DICT_TARGET]
    return f'''(** Generated from [{report.installation_function}],
    [{generic.op}], [{fast.list_op}], and [{fast.dict_op}] in CPython
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_store_subscr Require Import StoreSubscr.

Import ListNotations.
Open Scope string_scope.

Module StoreSubscrConstructionExtracted.
  Import CPythonStoreSubscr.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition installation_source_file : string :=
    {_rocq_string(report.installation_source_file)}.
  Definition installation_function : string :=
    {_rocq_string(report.installation_function)}.
  Definition generic_source_file : string :=
    {_rocq_string(generic.source_file)}.
  Definition generic_op : string := {_rocq_string(generic.op)}.
  Definition generic_op_line : nat := {generic.source_line}.
  Definition generic_setitem_line : nat := {generic.setitem_line}.
  Definition generic_decref_line : nat := {generic.decref_inputs_line}.
  Definition generic_error_line : nat := {generic.error_check_line}.

  Definition list_install_line : nat := {list_path.source_line}.
  Definition list_branch_conditions : list string :=
    {_string_list([fact.condition for fact in list_path.branch_facts])}.
  Definition list_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in list_path.branch_facts])}.
  Definition list_fast_line : nat := {fast.list_source_line}.

  Definition dict_install_line : nat := {dict_path.source_line}.
  Definition dict_branch_conditions : list string :=
    {_string_list([fact.condition for fact in dict_path.branch_facts])}.
  Definition dict_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in dict_path.branch_facts])}.
  Definition dict_fast_line : nat := {fast.dict_source_line}.

  Inductive SuccessfulSourcePath : StoreSubscrKind -> Prop :=
  | source_list_int_path : SuccessfulSourcePath StoreListInt
  | source_dict_path : SuccessfulSourcePath StoreDict.

  Record InstalledInput (kind : StoreSubscrKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }}.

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
End StoreSubscrConstructionExtracted.

Print Assumptions
  StoreSubscrConstructionExtracted.source_installation_sound.
Print Assumptions
  StoreSubscrConstructionExtracted.source_generic_step_sound.
'''
