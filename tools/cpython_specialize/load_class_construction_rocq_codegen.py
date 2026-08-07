from __future__ import annotations

from .load_class_construction import (
    LoadClassConstruction,
    LoadClassConstructionReport,
    load_class_source_protocol,
)


class LoadClassConstructionCodegenError(RuntimeError):
    pass


EXPECTED_BINDINGS = {
    "immutable-class-version@type-version": (
        (1, 2, "type_version", "tp_version", "type_version"),
        (5, 4, "descr", "descr", "descr"),
    ),
    "metaclass@type-version+class@keys-version": (
        (1, 2, "type_version", "meta_version", "type_version"),
        (3, 2, "keys_version", "tp_version", "type_version"),
        (5, 4, "descr", "descr", "descr"),
    ),
    "class@type-version+metaclass@keys-version": (
        (1, 2, "type_version", "tp_version", "type_version"),
        (3, 2, "keys_version", "meta_version", "type_version"),
        (5, 4, "descr", "descr", "descr"),
    ),
}


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def _prefix(opcode: str) -> str:
    return opcode.removeprefix("LOAD_ATTR_").lower()


def _validate(item: LoadClassConstruction) -> None:
    if item.construction_function != "specialize_class_load_attr":
        raise LoadClassConstructionCodegenError("class construction function changed")
    if item.cache_type != "_PyLoadMethodCache" or item.cache_size != 9:
        raise LoadClassConstructionCodegenError("class cache layout changed")
    if item.deopt_target != "LOAD_ATTR":
        raise LoadClassConstructionCodegenError(f"{item.target_opcode} deopt changed")
    expected_contract_prefix = (
        "trusted:macro:" if item.metaclass_check else "trusted:uop:_"
    )
    if not item.fast_contract.startswith(expected_contract_prefix):
        raise LoadClassConstructionCodegenError(
            f"{item.target_opcode} fast contract changed"
        )
    bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    source_protocol = load_class_source_protocol(item)
    if bindings != EXPECTED_BINDINGS[source_protocol]:
        raise LoadClassConstructionCodegenError(
            f"{item.target_opcode} cache join changed: {bindings}"
        )
    expected_fact = (("metaclass_check", item.metaclass_check),)
    facts = tuple(
        (fact.condition, fact.branch_taken)
        for fact in item.installation_branch_facts
    )
    if facts != expected_fact:
        raise LoadClassConstructionCodegenError(
            f"{item.target_opcode} installation path changed: {facts}"
        )
    expected_guard_count = 3 if item.metaclass_check else 2
    if len(item.execution_guards) != expected_guard_count:
        raise LoadClassConstructionCodegenError(
            f"{item.target_opcode} guard count changed"
        )
    for fragment in ("PyType_Check", "tp_version_tag"):
        if not any(fragment in guard for guard in item.execution_guards):
            raise LoadClassConstructionCodegenError(
                f"{item.target_opcode} lost guard {fragment}"
            )
    if item.excluded_exit_classes or item.excluded_exit_conditions:
        raise LoadClassConstructionCodegenError(
            f"{item.target_opcode} gained excluded runtime exit"
        )
    checks = [check.condition for check in item.failure_checks]
    for fragment in ("tp_getattro != _Py_type_getattro", "tp_version == 0"):
        if not any(fragment in check for check in checks):
            raise LoadClassConstructionCodegenError(
                f"{item.target_opcode} lost construction check {fragment}"
            )
    if item.metaclass_check and not any("meta_version == 0" in check for check in checks):
        raise LoadClassConstructionCodegenError("metaclass version check disappeared")
    if not any("PyType_Check ( owner )" in assertion for assertion in item.assertions):
        raise LoadClassConstructionCodegenError("class owner assertion disappeared")


def _metadata(item: LoadClassConstruction) -> str:
    prefix = _prefix(item.target_opcode)
    source_protocol = load_class_source_protocol(item)
    return f'''  Definition {prefix}_metaclass_check : bool :=
    {"true" if item.metaclass_check else "false"}.
  Definition {prefix}_install_line : nat := {item.install_source_line}.
  Definition {prefix}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in item.installation_branch_facts])}.
  Definition {prefix}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in item.installation_branch_facts])}.
  Definition {prefix}_cache_offsets : list nat :=
    {_nat_list([binding.offset for binding in item.cache_bindings])}.
  Definition {prefix}_layout_fields : list string :=
    {_string_list([binding.layout_field for binding in item.cache_bindings])}.
  Definition {prefix}_written_values : list string :=
    {_string_list([binding.written_value for binding in item.cache_bindings])}.
  Definition {prefix}_execution_uops : list string :=
    {_string_list([binding.execution_uop for binding in item.cache_bindings])}.
  Definition {prefix}_execution_guards : list string :=
    {_string_list(list(item.execution_guards))}.
  Definition {prefix}_source_protocol : string :=
    {_rocq_string(source_protocol)}.
'''


def generate_load_class_construction_rocq(
    report: LoadClassConstructionReport,
) -> str:
    expected_layout = (
        ("counter", 0, 1, None),
        ("type_version", 1, 2, None),
        ("keys_version", 3, 2, "union@3"),
        ("dict_offset", 3, 1, "union@3"),
        ("descr", 5, 4, None),
    )
    actual_layout = tuple(
        (field.name, field.offset, field.size, field.alternative_group)
        for field in report.cache_layout
    )
    if report.cache_size != 9 or actual_layout != expected_layout:
        raise LoadClassConstructionCodegenError(
            f"_PyLoadMethodCache layout changed: {actual_layout}"
        )
    constructions = {item.target_opcode: item for item in report.constructions}
    if not constructions or len(constructions) != len(report.constructions):
        raise LoadClassConstructionCodegenError(
            "class targets are absent or non-unique"
        )
    if {item.metaclass_check for item in constructions.values()} != {False, True}:
        raise LoadClassConstructionCodegenError("class route set changed")
    for item in constructions.values():
        _validate(item)
    metadata = "\n".join(
        _metadata(item)
        for item in sorted(
            constructions.values(), key=lambda item: item.metaclass_check
        )
    )
    return f'''(** Generated from CPython's path-sensitive
    [specialize_class_load_attr] cache construction and bytecode execution IR.
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrClassConstructionExtracted.
  Import CPythonLoadAttrClass.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition construction_function : string := "specialize_class_load_attr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].

{metadata}
  Record InstalledInput (kind : specialization_kind) : Type := {{
    installed_class_version : nat;
    installed_meta_version : nat;
    installed_descriptor : nat;
    installed_state : State;
    installed_class_version_nonzero : installed_class_version <> 0;
    installed_meta_version_required :
      kind = ClassWithMetaclassCheck -> installed_meta_version <> 0;
    installed_hybrid_contract :
      cache_sound
        {{| cache_kind := kind;
           expected_class_version := installed_class_version;
           expected_meta_version := installed_meta_version;
           cached_descriptor := installed_descriptor |}}
        installed_state;
  }}.

  Arguments installed_class_version {{kind}} _.
  Arguments installed_meta_version {{kind}} _.
  Arguments installed_descriptor {{kind}} _.
  Arguments installed_state {{kind}} _.
  Arguments installed_hybrid_contract {{kind}} _.

  Definition installed_cache {{kind}} (input : InstalledInput kind) : Cache :=
    {{| cache_kind := kind;
       expected_class_version := installed_class_version input;
       expected_meta_version := installed_meta_version input;
       cached_descriptor := installed_descriptor input |}}.

  Theorem installed_cache_sound :
    forall kind (input : InstalledInput kind),
      cache_sound (installed_cache input) (installed_state input).
  Proof. intros kind input. exact (installed_hybrid_contract input). Qed.

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End LoadAttrClassConstructionExtracted.

Print Assumptions LoadAttrClassConstructionExtracted.installed_cache_sound.
'''


def generate_load_class_capability_rocq(
    report: LoadClassConstructionReport,
) -> str:
    """Render one class LOAD_ATTR route without requiring its sibling."""

    expected_layout = (
        ("counter", 0, 1, None),
        ("type_version", 1, 2, None),
        ("keys_version", 3, 2, "union@3"),
        ("dict_offset", 3, 1, "union@3"),
        ("descr", 5, 4, None),
    )
    actual_layout = tuple(
        (field.name, field.offset, field.size, field.alternative_group)
        for field in report.cache_layout
    )
    if report.cache_size != 9 or actual_layout != expected_layout:
        raise LoadClassConstructionCodegenError(
            f"_PyLoadMethodCache layout changed: {actual_layout}"
        )
    if len(report.constructions) != 1:
        raise LoadClassConstructionCodegenError(
            "class LOAD_ATTR capability report must contain one route"
        )
    item = report.constructions[0]
    _validate(item)
    module = (
        "LoadAttrClassMetaclassConstructionExtracted"
        if item.metaclass_check
        else "LoadAttrClassImmutableConstructionExtracted"
    )
    return f'''(** Generated from one source-isolated
    [specialize_class_load_attr] route in {report.cpython_version}
    ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrClass.

Import ListNotations.
Open Scope string_scope.

Module {module}.
  Import CPythonLoadAttrClass.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition construction_function : string := "specialize_class_load_attr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].

{_metadata(item)}
  Record InstalledInput (kind : specialization_kind) : Type := {{
    installed_class_version : nat;
    installed_meta_version : nat;
    installed_descriptor : nat;
    installed_state : State;
    installed_class_version_nonzero : installed_class_version <> 0;
    installed_meta_version_required :
      kind = ClassWithMetaclassCheck -> installed_meta_version <> 0;
    installed_hybrid_contract :
      cache_sound
        {{| cache_kind := kind;
           expected_class_version := installed_class_version;
           expected_meta_version := installed_meta_version;
           cached_descriptor := installed_descriptor |}}
        installed_state;
  }}.

  Arguments installed_class_version {{kind}} _.
  Arguments installed_meta_version {{kind}} _.
  Arguments installed_descriptor {{kind}} _.
  Arguments installed_state {{kind}} _.
  Arguments installed_hybrid_contract {{kind}} _.

  Definition installed_cache {{kind}} (input : InstalledInput kind) : Cache :=
    {{| cache_kind := kind;
       expected_class_version := installed_class_version input;
       expected_meta_version := installed_meta_version input;
       cached_descriptor := installed_descriptor input |}}.

  Theorem installed_cache_sound :
    forall kind (input : InstalledInput kind),
      cache_sound (installed_cache input) (installed_state input).
  Proof. intros kind input. exact (installed_hybrid_contract input). Qed.

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End {module}.

Print Assumptions {module}.installed_cache_sound.
'''
