from __future__ import annotations

from .versioned_property import (
    VersionedPropertyConstruction,
    VersionedPropertyReport,
    versioned_property_source_protocol,
)


class VersionedPropertyCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _validate_binding_set(
    construction: VersionedPropertyConstruction,
    expected_written_value: str,
    expected_execution_name: str,
    expected_version_value: str = "tp_version",
    expected_version_name: str = "type_version",
) -> None:
    actual = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in construction.cache_bindings
    )
    expected = (
        (1, 2, "version", expected_version_value, expected_version_name),
        (3, 1, "index", expected_written_value, expected_execution_name),
    )
    if actual != expected:
        raise VersionedPropertyCodegenError(
            f"{construction.construction_kind} cache join changed: {actual}"
        )


def _validate(report: VersionedPropertyReport) -> dict[str, VersionedPropertyConstruction]:
    if report.cache_size != 4:
        raise VersionedPropertyCodegenError("_PyAttrCache size changed")
    layout = tuple((field.name, field.offset, field.size) for field in report.cache_layout)
    if layout != (("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)):
        raise VersionedPropertyCodegenError(f"_PyAttrCache layout changed: {layout}")
    constructions = {item.construction_kind: item for item in report.constructions}
    expected_kinds = {
        "INLINE_VALUES",
        "OBJECT_SLOT",
        "DUNDER_CLASS",
        "MATERIALIZED_DICT_HINT",
        "MODULE_DICT",
    }
    if set(constructions) != expected_kinds:
        raise VersionedPropertyCodegenError("versioned-property construction set changed")

    inline = constructions["INLINE_VALUES"]
    object_slot = constructions["OBJECT_SLOT"]
    dunder = constructions["DUNDER_CLASS"]
    hint = constructions["MATERIALIZED_DICT_HINT"]
    module = constructions["MODULE_DICT"]
    object_slot_protocol = versioned_property_source_protocol(object_slot)
    module_protocol = versioned_property_source_protocol(module)
    _validate_binding_set(inline, "( uint16_t ) offset", "offset")
    _validate_binding_set(object_slot, "( uint16_t ) offset", "index")
    _validate_binding_set(dunder, "( uint16_t ) offset", "index")
    _validate_binding_set(hint, "( uint16_t ) index", "hint")
    _validate_binding_set(
        module,
        "( uint16_t ) index",
        "index",
        "keys_version",
        "dict_version",
    )

    if (
        inline.target_opcode != "LOAD_ATTR_INSTANCE_VALUE"
        or inline.target_expression != "values_op"
        or inline.deopt_target != "LOAD_ATTR"
    ):
        raise VersionedPropertyCodegenError(
            "LOAD_ATTR_INSTANCE_VALUE routing changed"
        )
    if inline.fast_contract != "trusted:uop:_LOAD_ATTR_INSTANCE_VALUE":
        raise VersionedPropertyCodegenError(
            "LOAD_ATTR_INSTANCE_VALUE contract changed"
        )
    inline_conditions = [check.condition for check in inline.failure_checks]
    for fragment in ("index == DKIX_EMPTY", "offset != ( uint16_t ) offset"):
        if not any(fragment in condition for condition in inline_conditions):
            raise VersionedPropertyCodegenError(
                f"INLINE_VALUES lost construction check {fragment}"
            )
    for fragment in (
        "PyUnicode_CheckExact",
        "index != DKIX_ERROR",
        "index >= 0",
        "InlineValues",
    ):
        if not any(fragment in assertion for assertion in inline.assertions):
            raise VersionedPropertyCodegenError(
                f"INLINE_VALUES lost assertion {fragment}"
            )
    for fragment in ("tp_version_tag", "InlineValues", "attr_o == NULL"):
        if not any(fragment in guard for guard in inline.execution_guards):
            raise VersionedPropertyCodegenError(
                f"INSTANCE_VALUE lost execution guard {fragment}"
            )
    if inline.excluded_exit_classes != ("free_threaded_retry",) or not any(
        "! increfed" in condition for condition in inline.excluded_exit_conditions
    ):
        raise VersionedPropertyCodegenError(
            "LOAD_ATTR_INSTANCE_VALUE free-threaded exclusion changed"
        )

    for item in (object_slot, dunder):
        if item.target_opcode != "LOAD_ATTR_SLOT" or item.deopt_target != "LOAD_ATTR":
            raise VersionedPropertyCodegenError("LOAD_ATTR_SLOT routing changed")
        if item.fast_contract != "trusted:uop:_LOAD_ATTR_SLOT":
            raise VersionedPropertyCodegenError("LOAD_ATTR_SLOT contract changed")
        for fragment in ("tp_version_tag", "attr_o == NULL"):
            if not any(fragment in guard for guard in item.execution_guards):
                raise VersionedPropertyCodegenError(
                    f"LOAD_ATTR_SLOT lost execution guard {fragment}"
                )
        if item.excluded_exit_classes != ("free_threaded_retry",) or not any(
            "! increfed" in condition for condition in item.excluded_exit_conditions
        ):
            raise VersionedPropertyCodegenError(
                "LOAD_ATTR_SLOT free-threaded exclusion changed"
            )

    object_conditions = [check.condition for check in object_slot.failure_checks]
    for fragment in (
        "PyObject_TypeCheck",
        "Py_AUDIT_READ",
        "offset != ( uint16_t ) offset",
    ):
        if not any(fragment in condition for condition in object_conditions):
            raise VersionedPropertyCodegenError(f"OBJECT_SLOT lost check {fragment}")
    object_slot_protocol = versioned_property_source_protocol(object_slot)
    versioned_property_source_protocol(dunder)
    for assertion in ("dmem -> type ==", "offset > 0"):
        if not any(assertion in item for item in object_slot.assertions):
            raise VersionedPropertyCodegenError(f"OBJECT_SLOT lost assertion {assertion}")
    if not any("offsetof ( PyObject , ob_type )" in b.expression for b in dunder.source_bindings):
        raise VersionedPropertyCodegenError("DUNDER_CLASS offset source changed")

    if hint.target_opcode != "LOAD_ATTR_WITH_HINT" or hint.target_expression != "hint_op":
        raise VersionedPropertyCodegenError("LOAD_ATTR_WITH_HINT dataflow changed")
    hint_conditions = [check.condition for check in hint.failure_checks]
    for fragment in ("_PyDict_HasSplitTable", "index != ( uint16_t ) index"):
        if not any(fragment in condition for condition in hint_conditions):
            raise VersionedPropertyCodegenError(f"WITH_HINT lost check {fragment}")
    for fragment in (
        "tp_version_tag",
        "dict == NULL",
        "hint >=",
        "dk_kind != DICT_KEYS_UNICODE",
        "me_key ) != name",
        "attr_o == NULL",
    ):
        if not any(fragment in guard for guard in hint.execution_guards):
            raise VersionedPropertyCodegenError(f"WITH_HINT lost guard {fragment}")
    if hint.excluded_exit_classes != (
        "free_threaded_retry",
        "free_threaded_retry",
    ):
        raise VersionedPropertyCodegenError("WITH_HINT exclusion classes changed")
    for fragment in ("_Py_IsOwnedByCurrentThread", "! increfed"):
        if not any(fragment in condition for condition in hint.excluded_exit_conditions):
            raise VersionedPropertyCodegenError(
                f"WITH_HINT lost excluded condition {fragment}"
            )

    if module.target_opcode != "LOAD_ATTR_MODULE" or module.deopt_target != "LOAD_ATTR":
        raise VersionedPropertyCodegenError("LOAD_ATTR_MODULE routing changed")
    if module.fast_contract != "trusted:uop:_LOAD_ATTR_MODULE":
        raise VersionedPropertyCodegenError("LOAD_ATTR_MODULE contract changed")
    module_checks = [check.condition for check in module.failure_checks]
    for fragment in (
        "dk_kind != DICT_KEYS_UNICODE",
        "index != ( uint16_t ) index",
        "keys_version == 0",
    ):
        if not any(fragment in condition for condition in module_checks):
            raise VersionedPropertyCodegenError(
                f"LOAD_ATTR_MODULE lost construction check {fragment}"
            )
    module_protocol = versioned_property_source_protocol(module)
    for fragment in ("tp_getattro", "dk_version", "attr_o == NULL"):
        if not any(fragment in guard for guard in module.execution_guards):
            raise VersionedPropertyCodegenError(
                f"LOAD_ATTR_MODULE lost execution guard {fragment}"
            )
    if module.excluded_exit_classes != ("free_threaded_retry",) or not any(
        "! increfed" in condition for condition in module.excluded_exit_conditions
    ):
        raise VersionedPropertyCodegenError(
            "LOAD_ATTR_MODULE free-threaded exclusion changed"
        )
    return constructions


def generate_versioned_property_rocq(report: VersionedPropertyReport) -> str:
    constructions = _validate(report)
    inline = constructions["INLINE_VALUES"]
    object_slot = constructions["OBJECT_SLOT"]
    dunder = constructions["DUNDER_CLASS"]
    hint = constructions["MATERIALIZED_DICT_HINT"]
    module = constructions["MODULE_DICT"]
    object_slot_protocol = versioned_property_source_protocol(object_slot)
    module_protocol = versioned_property_source_protocol(module)
    return f'''(** Generated by [tools.cpython_specialize.versioned_property] from
    {report.cpython_version} ({report.commit}).  Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant LoadAttrSlot LoadAttrWithHint
  LoadAttrModule.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrVersionedPropertyConstructionExtracted.
  Import CPythonLoadAttrSlot.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source_file : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source_file : string :=
    {_rocq_string(report.layout_source_file)}.
  Definition cache_field_names : list string := ["counter"; "version"; "index"].
  Definition cache_offsets : list nat := [0; 1; 3].
  Definition cache_sizes : list nat := [1; 2; 1].

  Definition inline_values_source_line : nat := {inline.construction_source_line}.
  Definition inline_values_install_line : nat := {inline.install_source_line}.
  Definition inline_values_target_origin_line : nat := {inline.target_origin_line}.
  Definition inline_values_checks : list string :=
    {_string_list([item.condition for item in inline.failure_checks])}.
  Definition inline_values_assertions : list string :=
    {_string_list(list(inline.assertions))}.
  Definition inline_values_execution_guards : list string :=
    {_string_list(list(inline.execution_guards))}.
  Definition inline_values_excluded_conditions : list string :=
    {_string_list(list(inline.excluded_exit_conditions))}.

  Definition object_slot_source_line : nat := {object_slot.construction_source_line}.
  Definition object_slot_install_line : nat := {object_slot.install_source_line}.
  Definition object_slot_checks : list string :=
    {_string_list([item.condition for item in object_slot.failure_checks])}.
  Definition object_slot_source_protocol : string :=
    {_rocq_string(object_slot_protocol)}.
  Definition object_slot_assertions : list string :=
    {_string_list(list(object_slot.assertions))}.

  Definition dunder_class_source_line : nat := {dunder.construction_source_line}.
  Definition dunder_class_install_line : nat := {dunder.install_source_line}.
  Definition dunder_class_offset_expression : string :=
    "offsetof ( PyObject , ob_type )".

  Definition with_hint_source_line : nat := {hint.construction_source_line}.
  Definition with_hint_install_line : nat := {hint.install_source_line}.
  Definition with_hint_target_origin_line : nat := {hint.target_origin_line}.
  Definition with_hint_checks : list string :=
    {_string_list([item.condition for item in hint.failure_checks])}.
  Definition with_hint_execution_guards : list string :=
    {_string_list(list(hint.execution_guards))}.
  Definition with_hint_excluded_conditions : list string :=
    {_string_list(list(hint.excluded_exit_conditions))}.

  Definition module_source_line : nat := {module.construction_source_line}.
  Definition module_install_line : nat := {module.install_source_line}.
  Definition module_checks : list string :=
    {_string_list([item.condition for item in module.failure_checks])}.
  Definition module_source_protocol : string :=
    {_rocq_string(module_protocol)}.
  Definition module_execution_guards : list string :=
    {_string_list(list(module.execution_guards))}.
  Definition module_excluded_conditions : list string :=
    {_string_list(list(module.excluded_exit_conditions))}.

  Definition slot_execution_cache_names : list string :=
    ["type_version"; "index"].
  Definition with_hint_execution_cache_names : list string :=
    ["type_version"; "hint"].
  Definition slot_gil_only_excluded_conditions : list string :=
    {_string_list(list(object_slot.excluded_exit_conditions))}.

  Inductive source_slot_kind : Type :=
  | SourceObjectSlot
  | SourceDunderClass.

  Record InlineInstalledInput : Type := {{
    inline_installed_construction :
      CPythonLoadAttrCache.InlineCacheConstruction;
    inline_installed_state : CPythonLoadAttr.State;
    inline_installed_layout_contract :
      CPythonLoadAttrCache.type_version_layout_contract
        inline_installed_construction;
  }}.

  Definition inline_installed_cache (input : InlineInstalledInput)
      : CPythonLoadAttr.Cache :=
    CPythonLoadAttrCache.install_inline_cache
      (inline_installed_construction input).

  Theorem inline_installed_cache_sound :
    forall input,
      CPythonLoadAttr.cache_sound
        (inline_installed_cache input) (inline_installed_state input).
  Proof.
    intros input.
    apply CPythonLoadAttrCache.installed_cache_sound.
    exact (inline_installed_layout_contract input).
  Qed.

  (** The extractor establishes the cache write/read join.  This is the
      remaining semantic boundary: CPython's descriptor analysis, object
      layout, and recursive version invalidation preserve the routing fact. *)
  Definition type_version_layout_contract
      (version offset : nat) : Prop :=
    forall object,
      owner_type_version object = version ->
      owner_generic_behavior object = LookupSlot offset.

  Record InstalledInput : Type := {{
    installed_source_kind : source_slot_kind;
    installed_type_version : nat;
    installed_offset : nat;
    installed_state : State;
    installed_version_nonzero : installed_type_version <> 0;
    installed_layout_contract :
      type_version_layout_contract installed_type_version installed_offset;
  }}.

  Definition installed_cache (input : InstalledInput) : Cache :=
    {{| expected_type_version := installed_type_version input;
       cached_offset := installed_offset input |}}.

  Theorem installed_cache_sound :
    forall input,
      cache_sound (installed_cache input) (installed_state input).
  Proof.
    intros input object rest result Hstack Hversion Hmemory.
    unfold installed_cache in Hversion |- *.
    apply (installed_layout_contract input object).
    exact Hversion.
  Qed.

  Record HintInstalledInput : Type := {{
    hint_installed_type_version : nat;
    hint_installed_index : nat;
    hint_installed_state : CPythonLoadAttrWithHint.State;
    hint_installed_version_nonzero : hint_installed_type_version <> 0;
    hint_installed_routing :
      CPythonLoadAttrWithHint.routing_contract
        {{| CPythonLoadAttrWithHint.expected_type_version :=
              hint_installed_type_version;
           CPythonLoadAttrWithHint.cached_hint := hint_installed_index |}}
        hint_installed_state;
    hint_installed_dict_uniqueness :
      CPythonLoadAttrWithHint.dict_uniqueness hint_installed_state;
  }}.

  Definition hint_installed_cache (input : HintInstalledInput)
      : CPythonLoadAttrWithHint.Cache :=
    {{| CPythonLoadAttrWithHint.expected_type_version :=
          hint_installed_type_version input;
       CPythonLoadAttrWithHint.cached_hint := hint_installed_index input |}}.

  Theorem hint_installed_cache_sound :
    forall input,
      CPythonLoadAttrWithHint.cache_sound
        (hint_installed_cache input) (hint_installed_state input).
  Proof.
    intros input. split.
    - exact (hint_installed_routing input).
    - exact (hint_installed_dict_uniqueness input).
  Qed.

  Record ModuleInstalledInput : Type := {{
    module_installed_keys_version : nat;
    module_installed_index : nat;
    module_installed_state : CPythonLoadAttrModule.State;
    module_installed_version_nonzero : module_installed_keys_version <> 0;
    module_installed_routing :
      CPythonLoadAttrModule.routing_contract
        {{| CPythonLoadAttrModule.expected_keys_version :=
              module_installed_keys_version;
           CPythonLoadAttrModule.cached_index := module_installed_index |}}
        module_installed_state;
    module_installed_index_contract :
      CPythonLoadAttrModule.keys_version_index_contract
        {{| CPythonLoadAttrModule.expected_keys_version :=
              module_installed_keys_version;
           CPythonLoadAttrModule.cached_index := module_installed_index |}}
        module_installed_state;
    module_installed_dict_uniqueness :
      CPythonLoadAttrModule.dict_uniqueness module_installed_state;
  }}.

  Definition module_installed_cache (input : ModuleInstalledInput)
      : CPythonLoadAttrModule.Cache :=
    {{| CPythonLoadAttrModule.expected_keys_version :=
          module_installed_keys_version input;
       CPythonLoadAttrModule.cached_index := module_installed_index input |}}.

  Theorem module_installed_cache_sound :
    forall input,
      CPythonLoadAttrModule.cache_sound
        (module_installed_cache input) (module_installed_state input).
  Proof.
    intros input. split.
    - exact (module_installed_routing input).
    - split.
      + exact (module_installed_index_contract input).
      + exact (module_installed_dict_uniqueness input).
  Qed.

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End LoadAttrVersionedPropertyConstructionExtracted.

Print Assumptions
  LoadAttrVersionedPropertyConstructionExtracted.inline_installed_cache_sound.
Print Assumptions
  LoadAttrVersionedPropertyConstructionExtracted.installed_cache_sound.
Print Assumptions
  LoadAttrVersionedPropertyConstructionExtracted.hint_installed_cache_sound.
Print Assumptions
  LoadAttrVersionedPropertyConstructionExtracted.module_installed_cache_sound.
'''


_CAPABILITY_MODULES = {
    frozenset({"INLINE_VALUES"}): "LoadAttrInstanceValueConstructionExtracted",
    frozenset({"OBJECT_SLOT", "DUNDER_CLASS"}): "LoadAttrSlotConstructionExtracted",
    frozenset({"MATERIALIZED_DICT_HINT"}): "LoadAttrWithHintConstructionExtracted",
    frozenset({"MODULE_DICT"}): "LoadAttrModuleConstructionExtracted",
}


def _validate_capability_report(
    report: VersionedPropertyReport,
) -> tuple[str, dict[str, VersionedPropertyConstruction]]:
    if report.cache_size != 4:
        raise VersionedPropertyCodegenError("_PyAttrCache size changed")
    layout = tuple(
        (field.name, field.offset, field.size) for field in report.cache_layout
    )
    if layout != (("counter", 0, 1), ("version", 1, 2), ("index", 3, 1)):
        raise VersionedPropertyCodegenError(
            f"_PyAttrCache layout changed: {layout}"
        )
    constructions = {
        item.construction_kind: item for item in report.constructions
    }
    if len(constructions) != len(report.constructions):
        raise VersionedPropertyCodegenError(
            "versioned LOAD_ATTR capability construction is duplicated"
        )
    kinds = frozenset(constructions)
    try:
        module = _CAPABILITY_MODULES[kinds]
    except KeyError as error:
        raise VersionedPropertyCodegenError(
            f"unsupported versioned LOAD_ATTR capability: {sorted(kinds)}"
        ) from error

    for kind, item in constructions.items():
        if item.deopt_target != "LOAD_ATTR":
            raise VersionedPropertyCodegenError(f"{kind} deopt target changed")
        if kind == "INLINE_VALUES":
            _validate_binding_set(item, "( uint16_t ) offset", "offset")
            required_checks = (
                "index == DKIX_EMPTY",
                "offset != ( uint16_t ) offset",
            )
            required_guards = (
                "tp_version_tag",
                "InlineValues",
                "attr_o == NULL",
            )
        elif kind in {"OBJECT_SLOT", "DUNDER_CLASS"}:
            _validate_binding_set(item, "( uint16_t ) offset", "index")
            required_checks = (
                ("PyObject_TypeCheck", "Py_AUDIT_READ",
                 "offset != ( uint16_t ) offset")
                if kind == "OBJECT_SLOT"
                else ()
            )
            required_guards = ("tp_version_tag", "attr_o == NULL")
        elif kind == "MATERIALIZED_DICT_HINT":
            _validate_binding_set(item, "( uint16_t ) index", "hint")
            required_checks = (
                "_PyDict_HasSplitTable",
                "index != ( uint16_t ) index",
            )
            required_guards = (
                "tp_version_tag",
                "dict == NULL",
                "hint >=",
                "dk_kind != DICT_KEYS_UNICODE",
                "me_key ) != name",
                "attr_o == NULL",
            )
        else:
            _validate_binding_set(
                item,
                "( uint16_t ) index",
                "index",
                "keys_version",
                "dict_version",
            )
            required_checks = (
                "dk_kind != DICT_KEYS_UNICODE",
                "index != ( uint16_t ) index",
                "keys_version == 0",
            )
            required_guards = ("tp_getattro", "dk_version", "attr_o == NULL")
        conditions = tuple(check.condition for check in item.failure_checks)
        for fragment in required_checks:
            if not any(fragment in condition for condition in conditions):
                raise VersionedPropertyCodegenError(
                    f"{kind} lost construction check {fragment}"
                )
        for fragment in required_guards:
            if not any(fragment in guard for guard in item.execution_guards):
                raise VersionedPropertyCodegenError(
                    f"{kind} lost execution guard {fragment}"
                )
        if kind in {"OBJECT_SLOT", "DUNDER_CLASS", "MODULE_DICT"}:
            versioned_property_source_protocol(item)
    return module, constructions


def generate_versioned_property_capability_rocq(
    report: VersionedPropertyReport,
) -> str:
    """Render one direct LOAD_ATTR construction dependency slice."""

    module, constructions = _validate_capability_report(report)
    header = f'''(** Generated from one source-isolated versioned LOAD_ATTR route.
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Arith.
'''
    footer = f'''
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End {module}.
'''

    if "INLINE_VALUES" in constructions:
        item = constructions["INLINE_VALUES"]
        return header + f'''From CRIS.cpython_load_attr Require Import
  LoadAttrInstanceValue LoadAttrCacheInvariant.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttr CPythonLoadAttrCache.
  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_line : nat := {item.construction_source_line}.
  Definition install_line : nat := {item.install_source_line}.

  Record InlineInstalledInput : Type := {{
    inline_installed_construction : InlineCacheConstruction;
    inline_installed_state : State;
    inline_installed_layout_contract :
      type_version_layout_contract inline_installed_construction;
  }}.

  Definition inline_installed_cache (input : InlineInstalledInput) : Cache :=
    install_inline_cache (inline_installed_construction input).

  Theorem inline_installed_cache_sound :
    forall input s,
      cache_sound (inline_installed_cache input) s.
  Proof.
    intros input s. apply installed_cache_sound.
    exact (inline_installed_layout_contract input).
  Qed.
''' + footer + f'''
Print Assumptions {module}.inline_installed_cache_sound.
'''

    if "OBJECT_SLOT" in constructions:
        object_slot = constructions["OBJECT_SLOT"]
        dunder = constructions["DUNDER_CLASS"]
        object_slot_protocol = versioned_property_source_protocol(object_slot)
        return header + f'''From CRIS.cpython_load_attr Require Import LoadAttrSlot.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrSlot.
  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition object_slot_line : nat := {object_slot.construction_source_line}.
  Definition dunder_class_line : nat := {dunder.construction_source_line}.
  Definition source_protocol : string :=
    {_rocq_string(object_slot_protocol)}.

  Inductive source_slot_kind : Type := SourceObjectSlot | SourceDunderClass.

  Definition type_version_layout_contract (version offset : nat) : Prop :=
    forall object,
      owner_type_version object = version ->
      owner_generic_behavior object = LookupSlot offset.

  Record InstalledInput : Type := {{
    installed_source_kind : source_slot_kind;
    installed_type_version : nat;
    installed_offset : nat;
    installed_state : State;
    installed_version_nonzero : installed_type_version <> 0;
    installed_layout_contract :
      type_version_layout_contract installed_type_version installed_offset;
  }}.

  Definition installed_cache (input : InstalledInput) : Cache :=
    {{| expected_type_version := installed_type_version input;
       cached_offset := installed_offset input |}}.

  Theorem installed_cache_sound :
    forall input, cache_sound (installed_cache input) (installed_state input).
  Proof.
    intros input object rest result Hstack Hversion Hmemory.
    unfold installed_cache in Hversion |- *.
    apply (installed_layout_contract input object). exact Hversion.
  Qed.
''' + footer + f'''
Print Assumptions {module}.installed_cache_sound.
'''

    if "MATERIALIZED_DICT_HINT" in constructions:
        item = constructions["MATERIALIZED_DICT_HINT"]
        return header + f'''From CRIS.cpython_load_attr Require Import LoadAttrWithHint.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrWithHint.
  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_line : nat := {item.construction_source_line}.
  Definition install_line : nat := {item.install_source_line}.

  Record HintInstalledInput : Type := {{
    hint_installed_type_version : nat;
    hint_installed_index : nat;
    hint_installed_state : State;
    hint_installed_version_nonzero : hint_installed_type_version <> 0;
    hint_installed_routing :
      routing_contract
        {{| expected_type_version := hint_installed_type_version;
           cached_hint := hint_installed_index |}} hint_installed_state;
    hint_installed_dict_uniqueness : dict_uniqueness hint_installed_state;
  }}.

  Definition hint_installed_cache (input : HintInstalledInput) : Cache :=
    {{| expected_type_version := hint_installed_type_version input;
       cached_hint := hint_installed_index input |}}.

  Theorem hint_installed_cache_sound :
    forall input,
      cache_sound (hint_installed_cache input) (hint_installed_state input).
  Proof.
    intros input. split.
    - exact (hint_installed_routing input).
    - exact (hint_installed_dict_uniqueness input).
  Qed.
''' + footer + f'''
Print Assumptions {module}.hint_installed_cache_sound.
'''

    item = constructions["MODULE_DICT"]
    module_protocol = versioned_property_source_protocol(item)
    return header + f'''From CRIS.cpython_load_attr Require Import LoadAttrModule.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrModule.
  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_line : nat := {item.construction_source_line}.
  Definition install_line : nat := {item.install_source_line}.
  Definition source_protocol : string := {_rocq_string(module_protocol)}.

  Record ModuleInstalledInput : Type := {{
    module_installed_keys_version : nat;
    module_installed_index : nat;
    module_installed_state : State;
    module_installed_version_nonzero : module_installed_keys_version <> 0;
    module_installed_routing :
      routing_contract
        {{| expected_keys_version := module_installed_keys_version;
           cached_index := module_installed_index |}} module_installed_state;
    module_installed_index_contract :
      keys_version_index_contract
        {{| expected_keys_version := module_installed_keys_version;
           cached_index := module_installed_index |}} module_installed_state;
    module_installed_dict_uniqueness : dict_uniqueness module_installed_state;
  }}.

  Definition module_installed_cache (input : ModuleInstalledInput) : Cache :=
    {{| expected_keys_version := module_installed_keys_version input;
       cached_index := module_installed_index input |}}.

  Theorem module_installed_cache_sound :
    forall input,
      cache_sound (module_installed_cache input) (module_installed_state input).
  Proof.
    intros input. split.
    - exact (module_installed_routing input).
    - split.
      + exact (module_installed_index_contract input).
      + exact (module_installed_dict_uniqueness input).
  Qed.
''' + footer + f'''
Print Assumptions {module}.module_installed_cache_sound.
'''
