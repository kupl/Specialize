from __future__ import annotations

from .store_attr_construction import (
    StoreAttrConstructionReport,
    StoreAttrManagedConstruction,
)


class StoreAttrConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def _nat_list(values: tuple[int, ...]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def _nat_lists(values: tuple[tuple[int, ...], ...]) -> str:
    return "[" + "; ".join(_nat_list(value) for value in values) + "]"


def _validate_managed(
    construction: StoreAttrManagedConstruction,
    *,
    kind: str,
    function_name: str,
    target_expression: str,
    written_index: str,
    execution_index: str,
    failure_fragments: tuple[str, ...],
    routing_fragments: tuple[tuple[str, bool], ...],
    expected_parts: tuple[str, ...],
    guard_fragments: tuple[str, ...],
    expected_stack_offsets: tuple[tuple[int, ...], ...],
) -> None:
    target = construction.target_opcode
    if (
        construction.construction_kind != kind
        or construction.construction_function != function_name
        or construction.target_expression != target_expression
        or construction.target_origin_switch_cases != ("ABSENT",)
        or construction.routing_function != "specialize_dict_access"
        or construction.cache_type != "_PyAttrCache"
        or construction.cache_size != 4
        or construction.deopt_target != "STORE_ATTR"
        or construction.fast_contract != f"trusted:uop:_{target}"
    ):
        raise StoreAttrConstructionCodegenError(f"{target} routing changed")
    bindings = tuple(
        (
            item.offset,
            item.size,
            item.layout_field,
            item.written_value,
            item.execution_name,
        )
        for item in construction.cache_bindings
    )
    expected_bindings = (
        (1, 2, "version", "tp_version", "type_version"),
        (3, 1, "index", written_index, execution_index),
    )
    if bindings != expected_bindings:
        raise StoreAttrConstructionCodegenError(
            f"{target} cache join changed: {bindings}"
        )
    checks = [item.condition for item in construction.failure_checks]
    for fragment in failure_fragments:
        if not any(fragment in condition for condition in checks):
            raise StoreAttrConstructionCodegenError(
                f"{target} lost construction check {fragment}"
            )
    paths = construction.routing_path_conditions
    for fragment, branch_taken in routing_fragments:
        if not any(
            fragment in item.condition and item.branch_taken is branch_taken
            for item in paths
        ):
            raise StoreAttrConstructionCodegenError(
                f"{target} lost routing edge {fragment}:{branch_taken}"
            )
    if construction.macro_parts != expected_parts:
        raise StoreAttrConstructionCodegenError(f"{target} macro changed")
    if len(construction.execution_guards) != len(guard_fragments):
        raise StoreAttrConstructionCodegenError(f"{target} guard count changed")
    for fragment in guard_fragments:
        if not any(fragment in guard for guard in construction.execution_guards):
            raise StoreAttrConstructionCodegenError(
                f"{target} lost execution guard {fragment}"
            )
    if construction.execution_guard_stack_offsets != expected_stack_offsets:
        raise StoreAttrConstructionCodegenError(
            f"{target} guard stack dataflow changed: "
            f"{construction.execution_guard_stack_offsets}"
        )


def generate_store_attr_construction_rocq(
    report: StoreAttrConstructionReport,
) -> str:
    if report.schema_version != 2:
        raise StoreAttrConstructionCodegenError(
            f"STORE_ATTR construction schema changed: {report.schema_version}"
        )
    slot = report.slot
    instance = report.instance_value
    hint = report.with_hint
    layout = tuple((item.name, item.offset, item.size) for item in report.cache_layout)
    if layout != (("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)):
        raise StoreAttrConstructionCodegenError(
            f"_PyAttrCache layout changed: {layout}"
        )
    if (
        slot.construction_function != "_Py_Specialize_StoreAttr"
        or slot.construction_case != "OBJECT_SLOT"
        or slot.descriptor_analysis_function != "analyze_descriptor_store"
        or slot.deopt_target != "STORE_ATTR"
        or slot.fast_contract != f"trusted:uop:_{slot.target_opcode}"
    ):
        raise StoreAttrConstructionCodegenError("STORE_ATTR_SLOT routing changed")
    bindings = tuple(
        (
            item.offset,
            item.size,
            item.layout_field,
            item.written_value,
            item.execution_name,
        )
        for item in slot.cache_bindings
    )
    if bindings != (
        (1, 2, "version", "tp_version", "type_version"),
        (3, 1, "index", "( uint16_t ) offset", "index"),
    ):
        raise StoreAttrConstructionCodegenError(
            f"STORE_ATTR_SLOT cache join changed: {bindings}"
        )
    checks = [item.condition for item in slot.failure_checks]
    for fragment in (
        "_PyType_IsReady",
        "PyModule_CheckExact",
        "tp_version == 0",
        "PyObject_TypeCheck",
        "_Py_AFTER_ITEMS",
        "Py_READONLY",
        "offset != ( uint16_t ) offset",
    ):
        if not any(fragment in condition for condition in checks):
            raise StoreAttrConstructionCodegenError(
                f"STORE_ATTR_SLOT lost construction check {fragment}"
            )
    for fragment in ("tp_version_tag", "LOCK_OBJECT"):
        if not any(fragment in guard for guard in slot.execution_guards):
            raise StoreAttrConstructionCodegenError(
                f"STORE_ATTR_SLOT lost execution guard {fragment}"
            )
    expected_parts = (
        "unused/1",
        "_RECORD_TOS_TYPE",
        "_GUARD_TYPE_VERSION",
        "_STORE_ATTR_SLOT",
        "_POP_TOP",
    )
    if slot.macro_parts != expected_parts:
        raise StoreAttrConstructionCodegenError("STORE_ATTR_SLOT macro changed")

    _validate_managed(
        instance,
        kind="MANAGED_INLINE",
        function_name="specialize_dict_access_inline",
        target_expression="values_op",
        written_index="( uint16_t ) offset",
        execution_index="offset",
        failure_fragments=("index == DKIX_EMPTY", "offset != ( uint16_t ) offset"),
        routing_fragments=(
            ("Py_TPFLAGS_MANAGED_DICT", False),
            ("Py_TPFLAGS_INLINE_VALUES", True),
            ("dict == NULL", True),
        ),
        expected_parts=(
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_LOCK_OBJECT",
            "_GUARD_TYPE_VERSION_LOCKED",
            "_GUARD_DORV_NO_DICT",
            "_STORE_ATTR_INSTANCE_VALUE",
            "_POP_TOP",
        ),
        guard_fragments=("LOCK_OBJECT", "tp_version_tag", "_PyObject_GetManagedDict"),
        # The _LOCK_OBJECT uop calls its formal operand [value], but macro
        # composition places the STORE_ATTR owner at stack offset zero here.
        expected_stack_offsets=((0,), (0,), (0,)),
    )
    _validate_managed(
        hint,
        kind="MATERIALIZED_DICT_HINT",
        function_name="specialize_dict_access_hint",
        target_expression="hint_op",
        written_index="( uint16_t ) index",
        execution_index="hint",
        failure_fragments=("_PyDict_HasSplitTable", "index != ( uint16_t ) index"),
        routing_fragments=(
            ("Py_TPFLAGS_MANAGED_DICT", False),
            ("Py_TPFLAGS_INLINE_VALUES", False),
            ("dict == NULL || ! PyDict_CheckExact", False),
        ),
        expected_parts=(
            "unused/1",
            "_RECORD_TOS_TYPE",
            "_GUARD_TYPE_VERSION",
            "_STORE_ATTR_WITH_HINT",
            "_POP_TOP",
        ),
        guard_fragments=(
            "tp_version_tag",
            "dict == NULL",
            "LOCK_OBJECT",
            "hint >=",
            "me_key != name",
            "old_value == NULL",
        ),
        expected_stack_offsets=(
            (0,),
            (1, 0),
            (1, 0),
            (1, 0),
            (1, 0),
            (1, 0),
        ),
    )

    instance_checks = [item.condition for item in instance.failure_checks]
    hint_checks = [item.condition for item in hint.failure_checks]
    instance_paths = instance.routing_path_conditions
    hint_paths = hint.routing_path_conditions

    return f'''(** Generated from STORE_ATTR construction, cache layout, and execution
    sources in CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module StoreAttrConstructionExtracted.
  Import CPythonStoreAttr.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source_file : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition execution_source_file : string :=
    {_rocq_string(report.execution_source_file)}.
  Definition layout_source_file : string :=
    {_rocq_string(report.layout_source_file)}.
  Definition construction_function : string :=
    {_rocq_string(slot.construction_function)}.
  Definition construction_case : string := "OBJECT_SLOT".
  Definition construction_source_line : nat := {slot.construction_source_line}.
  Definition install_source_line : nat := {slot.install_source_line}.
  Definition descriptor_analysis_function : string :=
    "analyze_descriptor_store".
  Definition cache_field_names : list string :=
    ["counter"; "version"; "index"].
  Definition cache_offsets : list nat := [0; 1; 3].
  Definition cache_sizes : list nat := [1; 2; 1].
  Definition cache_written_values : list string :=
    ["tp_version"; "( uint16_t ) offset"].
  Definition execution_cache_names : list string :=
    ["type_version"; "index"].
  Definition construction_checks : list string :=
    {_string_list(checks)}.
  Definition construction_assertions : list string :=
    {_string_list(list(slot.assertions))}.
  Definition execution_guards : list string :=
    {_string_list(list(slot.execution_guards))}.
  Definition instance_value_construction_function : string :=
    {_rocq_string(instance.construction_function)}.
  Definition instance_value_construction_source_line : nat :=
    {instance.construction_source_line}.
  Definition instance_value_install_source_line : nat :=
    {instance.install_source_line}.
  Definition instance_value_target_origin_line : nat :=
    {instance.target_origin_line}.
  Definition instance_value_target_origin_cases : list string :=
    {_string_list(list(instance.target_origin_switch_cases))}.
  Definition instance_value_routing_conditions : list string :=
    {_string_list([item.condition for item in instance_paths])}.
  Definition instance_value_routing_branches : list bool :=
    {_bool_list([item.branch_taken for item in instance_paths])}.
  Definition instance_value_construction_checks : list string :=
    {_string_list(instance_checks)}.
  Definition instance_value_cache_written_values : list string :=
    {_string_list([item.written_value for item in instance.cache_bindings])}.
  Definition instance_value_execution_cache_names : list string :=
    {_string_list([item.execution_name for item in instance.cache_bindings])}.
  Definition instance_value_execution_guards : list string :=
    {_string_list(list(instance.execution_guards))}.
  Definition instance_value_guard_stack_offsets : list (list nat) :=
    {_nat_lists(instance.execution_guard_stack_offsets)}.
  Definition with_hint_construction_function : string :=
    {_rocq_string(hint.construction_function)}.
  Definition with_hint_construction_source_line : nat :=
    {hint.construction_source_line}.
  Definition with_hint_install_source_line : nat :=
    {hint.install_source_line}.
  Definition with_hint_target_origin_line : nat :=
    {hint.target_origin_line}.
  Definition with_hint_target_origin_cases : list string :=
    {_string_list(list(hint.target_origin_switch_cases))}.
  Definition with_hint_routing_conditions : list string :=
    {_string_list([item.condition for item in hint_paths])}.
  Definition with_hint_routing_branches : list bool :=
    {_bool_list([item.branch_taken for item in hint_paths])}.
  Definition with_hint_construction_checks : list string :=
    {_string_list(hint_checks)}.
  Definition with_hint_cache_written_values : list string :=
    {_string_list([item.written_value for item in hint.cache_bindings])}.
  Definition with_hint_execution_cache_names : list string :=
    {_string_list([item.execution_name for item in hint.cache_bindings])}.
  Definition with_hint_execution_guards : list string :=
    {_string_list(list(hint.execution_guards))}.
  Definition with_hint_guard_stack_offsets : list (list nat) :=
    {_nat_lists(hint.execution_guard_stack_offsets)}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Definition type_version_slot_contract
      (version offset : nat) (s : State) : Prop :=
    cache_sound
      {{| expected_type_version := version; cached_offset := offset |}} s.

  Record InstalledInput : Type := {{
    installed_type_version : nat;
    installed_offset : nat;
    installed_state : State;
    installed_version_nonzero : installed_type_version <> 0;
    installed_routing_contract :
      type_version_slot_contract
        installed_type_version installed_offset installed_state;
  }}.

  Definition installed_cache (input : InstalledInput) : Cache :=
    {{| expected_type_version := installed_type_version input;
       cached_offset := installed_offset input |}}.

  Theorem installed_cache_sound :
    forall input, cache_sound (installed_cache input) (installed_state input).
  Proof. intros input. exact (installed_routing_contract input). Qed.

  Definition type_version_instance_value_contract
      (version offset : nat) (s : State) : Prop :=
    instance_value_cache_sound
      {{| expected_type_version := version; cached_offset := offset |}} s.

  Record InstanceValueInstalledInput : Type := {{
    instance_value_installed_type_version : nat;
    instance_value_installed_offset : nat;
    instance_value_installed_state : State;
    instance_value_installed_version_nonzero :
      instance_value_installed_type_version <> 0;
    instance_value_installed_routing_contract :
      type_version_instance_value_contract
        instance_value_installed_type_version
        instance_value_installed_offset
        instance_value_installed_state;
  }}.

  Definition instance_value_installed_cache
      (input : InstanceValueInstalledInput) : Cache :=
    {{| expected_type_version :=
          instance_value_installed_type_version input;
       cached_offset := instance_value_installed_offset input |}}.

  Theorem instance_value_installed_cache_sound :
    forall input,
      instance_value_cache_sound
        (instance_value_installed_cache input)
        (instance_value_installed_state input).
  Proof.
    intros input. exact (instance_value_installed_routing_contract input).
  Qed.

  Definition type_version_with_hint_contract
      (version hint_index : nat) (s : State) : Prop :=
    with_hint_cache_sound
      {{| expected_type_version := version; cached_offset := hint_index |}} s.

  Record WithHintInstalledInput : Type := {{
    with_hint_installed_type_version : nat;
    with_hint_installed_hint : nat;
    with_hint_installed_state : State;
    with_hint_installed_version_nonzero :
      with_hint_installed_type_version <> 0;
    with_hint_installed_routing_contract :
      type_version_with_hint_contract
        with_hint_installed_type_version
        with_hint_installed_hint
        with_hint_installed_state;
  }}.

  Definition with_hint_installed_cache
      (input : WithHintInstalledInput) : Cache :=
    {{| expected_type_version := with_hint_installed_type_version input;
       cached_offset := with_hint_installed_hint input |}}.

  Theorem with_hint_installed_cache_sound :
    forall input,
      with_hint_cache_sound
        (with_hint_installed_cache input)
        (with_hint_installed_state input).
  Proof. intros input. exact (with_hint_installed_routing_contract input). Qed.
End StoreAttrConstructionExtracted.

Print Assumptions StoreAttrConstructionExtracted.installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted.instance_value_installed_cache_sound.
Print Assumptions
  StoreAttrConstructionExtracted.with_hint_installed_cache_sound.
'''
