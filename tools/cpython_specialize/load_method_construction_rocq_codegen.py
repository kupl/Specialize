from __future__ import annotations

from .load_method_construction import (
    LOAD_METHOD_CONSTRUCTION_SCHEMA_VERSION,
    LoadMethodConstruction,
    LoadMethodConstructionReport,
)


class LoadMethodConstructionCodegenError(RuntimeError):
    pass


EXPECTED_BINDINGS = {
    "WITH_VALUES": (
        (
            (1, 2, "type_version", "tp_version", "type_version"),
            (3, 2, "keys_version", "shared_keys_version", "keys_version"),
            (5, 4, "descr", "descr", "descr"),
        ),
        (
            (1, 2, "type_version", "tp_version", "type_version"),
            (5, 4, "descr", "descr", "descr"),
        ),
    ),
    "NO_DICT": ((
        (1, 2, "type_version", "tp_version", "type_version"),
        (5, 4, "descr", "descr", "descr"),
    ),),
    "LAZY_DICT": ((
        (1, 2, "type_version", "tp_version", "type_version"),
        (3, 1, "dict_offset", "( uint16_t ) dictoffset", "dictoffset"),
        (5, 4, "descr", "descr", "descr"),
    ),),
}

def _expected_branch_facts(
    profile: str, is_method: bool
) -> tuple[tuple[str, bool], ...]:
    route = {
        "WITH_VALUES": (("tp_flags & Py_TPFLAGS_INLINE_VALUES", True),),
        "NO_DICT": (
            ("tp_flags & Py_TPFLAGS_INLINE_VALUES", False),
            ("dictoffset == 0", True),
        ),
        "LAZY_DICT": (
            ("tp_flags & Py_TPFLAGS_INLINE_VALUES", False),
            ("dictoffset == 0", False),
        ),
    }.get(profile)
    if route is None:
        raise LoadMethodConstructionCodegenError(
            f"unknown load-method construction profile {profile}"
        )
    return (*route, ("is_method", is_method))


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


def _validate_construction(item: LoadMethodConstruction) -> None:
    if item.construction_function != "specialize_attr_loadclassattr":
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed construction function"
        )
    if item.cache_type != "_PyLoadMethodCache" or item.cache_size != 9:
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed cache layout"
        )
    if item.deopt_target != "LOAD_ATTR":
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed deopt target"
        )
    if item.fast_contract != f"trusted:uop:_{item.target_opcode}":
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed fast contract"
        )
    if item.profile not in EXPECTED_BINDINGS:
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} has an unknown cache profile"
        )
    actual_bindings = tuple(
        (
            binding.offset,
            binding.size,
            binding.layout_field,
            binding.written_value,
            binding.execution_name,
        )
        for binding in item.cache_bindings
    )
    if actual_bindings not in EXPECTED_BINDINGS[item.profile]:
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed cache write/read join: {actual_bindings}"
        )
    branch_facts = tuple(
        (fact.condition, fact.branch_taken)
        for fact in item.installation_branch_facts
    )
    if branch_facts != _expected_branch_facts(item.profile, item.is_method):
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed installation path: {branch_facts}"
        )
    type_version_only_with_values = (
        item.profile == "WITH_VALUES"
        and actual_bindings == EXPECTED_BINDINGS["WITH_VALUES"][1]
    )
    expected_guard_fragments = {
        "WITH_VALUES": (
            ("tp_version_tag", "-> valid")
            if type_version_only_with_values
            else ("tp_version_tag", "ivs -> valid", "dk_version")
        ),
        "NO_DICT": ("tp_version_tag",),
        "LAZY_DICT": ("tp_version_tag", "dict != NULL"),
    }[item.profile]
    if len(item.execution_guards) != len(expected_guard_fragments):
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed guard count"
        )
    for fragment in expected_guard_fragments:
        if not any(fragment in guard for guard in item.execution_guards):
            raise LoadMethodConstructionCodegenError(
                f"{item.target_opcode} lost execution guard {fragment}"
            )
    if item.excluded_exit_classes or item.excluded_exit_conditions:
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} gained an excluded runtime exit"
        )
    checks = [check.condition for check in item.failure_checks]
    required_checks = {
        "WITH_VALUES": ("shared_keys_version == 0",),
        "NO_DICT": ("dictoffset < 0 || dictoffset >",),
        "LAZY_DICT": ("dictoffset < 0 || dictoffset >", "dict"),
    }[item.profile]
    for fragment in required_checks:
        if not any(fragment in check for check in checks):
            raise LoadMethodConstructionCodegenError(
                f"{item.target_opcode} lost construction check {fragment}"
            )
    if not any("descr != NULL" in assertion for assertion in item.assertions):
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} lost non-null descriptor assertion"
        )
    deferred = [
        check
        for check in item.failure_checks
        if "_PyObject_HasDeferredRefcount" in check.condition
    ]
    if len(deferred) != 1 or deferred[0].feature_condition != (
        "defined(Py_GIL_DISABLED)",
    ):
        raise LoadMethodConstructionCodegenError(
            f"{item.target_opcode} changed free-threaded construction boundary"
        )


def _metadata(item: LoadMethodConstruction) -> str:
    prefix = _prefix(item.target_opcode)
    return f'''  Definition {prefix}_profile : string := {_rocq_string(item.profile)}.
  Definition {prefix}_is_method : bool :=
    {"true" if item.is_method else "false"}.
  Definition {prefix}_install_line : nat := {item.install_source_line}.
  Definition {prefix}_target_expression : string :=
    {_rocq_string(item.target_expression)}.
  Definition {prefix}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in item.installation_branch_facts])}.
  Definition {prefix}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in item.installation_branch_facts])}.
  Definition {prefix}_cache_offsets : list nat :=
    {_nat_list([binding.offset for binding in item.cache_bindings])}.
  Definition {prefix}_cache_sizes : list nat :=
    {_nat_list([binding.size for binding in item.cache_bindings])}.
  Definition {prefix}_layout_fields : list string :=
    {_string_list([binding.layout_field for binding in item.cache_bindings])}.
  Definition {prefix}_written_values : list string :=
    {_string_list([binding.written_value for binding in item.cache_bindings])}.
  Definition {prefix}_execution_names : list string :=
    {_string_list([binding.execution_name for binding in item.cache_bindings])}.
  Definition {prefix}_execution_guards : list string :=
    {_string_list(list(item.execution_guards))}.
'''


def generate_load_method_construction_rocq(
    report: LoadMethodConstructionReport,
) -> str:
    if report.schema_version != LOAD_METHOD_CONSTRUCTION_SCHEMA_VERSION:
        raise LoadMethodConstructionCodegenError(
            "load-method construction schema changed"
        )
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
        raise LoadMethodConstructionCodegenError(
            f"_PyLoadMethodCache layout changed: {actual_layout}"
        )
    constructions = {item.target_opcode: item for item in report.constructions}
    if not constructions or len(constructions) != len(report.constructions):
        raise LoadMethodConstructionCodegenError(
            "method/nondescriptor construction targets are absent or non-unique"
        )
    for item in constructions.values():
        _validate_construction(item)
    order = {"WITH_VALUES": 0, "NO_DICT": 1, "LAZY_DICT": 2}
    ordered = sorted(
        constructions.values(),
        key=lambda item: (
            order[item.profile], not item.is_method, item.target_opcode
        ),
    )
    metadata = "\n".join(_metadata(item) for item in ordered)
    return f'''(** Generated from CPython's path-sensitive
    [specialize_attr_loadclassattr] cache construction and bytecode execution
    IR. {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_attr Require Import LoadAttrMethod.

Import ListNotations.
Open Scope string_scope.

Module LoadAttrMethodConstructionExtracted.
  Import CPythonLoadAttrMethod.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source : string := {_rocq_string(report.layout_source_file)}.
  Definition construction_function : string := "specialize_attr_loadclassattr".
  Definition cache_type : string := "_PyLoadMethodCache".
  Definition cache_size : nat := 9.
  Definition cache_field_names : list string :=
    ["counter"; "type_version"; "keys_version"; "dict_offset"; "descr"].
  Definition cache_offsets : list nat := [0; 1; 3; 3; 5].
  Definition cache_sizes : list nat := [1; 2; 2; 1; 4].

{metadata}
  Record InstalledInput (kind : specialization_kind) : Type := {{
    installed_type_version : nat;
    installed_keys_version : nat;
    installed_dict_offset : nat;
    installed_descriptor : nat;
    installed_state : State;
    installed_type_version_nonzero : installed_type_version <> 0;
    installed_hybrid_contract :
      cache_sound
        {{| cache_kind := kind;
           expected_type_version := installed_type_version;
           expected_keys_version := installed_keys_version;
           cached_dict_offset := installed_dict_offset;
           cached_descriptor := installed_descriptor |}}
        installed_state;
  }}.

  Arguments installed_type_version {{kind}} _.
  Arguments installed_keys_version {{kind}} _.
  Arguments installed_dict_offset {{kind}} _.
  Arguments installed_descriptor {{kind}} _.
  Arguments installed_state {{kind}} _.
  Arguments installed_type_version_nonzero {{kind}} _.
  Arguments installed_hybrid_contract {{kind}} _.

  Definition installed_cache {{kind}} (input : InstalledInput kind) : Cache :=
    {{| cache_kind := kind;
       expected_type_version := installed_type_version input;
       expected_keys_version := installed_keys_version input;
       cached_dict_offset := installed_dict_offset input;
       cached_descriptor := installed_descriptor input |}}.

  Theorem installed_cache_sound :
    forall kind (input : InstalledInput kind),
      cache_sound (installed_cache input) (installed_state input).
  Proof. intros kind input. exact (installed_hybrid_contract input). Qed.

  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.
End LoadAttrMethodConstructionExtracted.

Print Assumptions LoadAttrMethodConstructionExtracted.installed_cache_sound.
'''
