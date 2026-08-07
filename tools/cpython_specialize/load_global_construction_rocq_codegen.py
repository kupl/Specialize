from __future__ import annotations

from .load_global_construction import (
    BUILTIN_TARGET,
    EXPECTED_PATHS,
    MODULE_TARGET,
    LoadGlobalConstructionReport,
)


class LoadGlobalConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _bool_list(values: list[bool]) -> str:
    return "[" + "; ".join("true" if value else "false" for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_load_global_construction_rocq(
    report: LoadGlobalConstructionReport,
) -> str:
    if report.schema_version != 1:
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL construction schema changed"
        )
    if not report.wrapper_uses_two_object_critical_section:
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL wrapper synchronization changed"
        )
    layout = tuple(
        (field.name, field.offset, field.size) for field in report.cache_layout
    )
    if report.cache_size != 4 or layout != (
        ("counter", 0, 1),
        ("module_keys_version", 1, 1),
        ("builtin_keys_version", 2, 1),
        ("index", 3, 1),
    ):
        raise LoadGlobalConstructionCodegenError(
            f"_PyLoadGlobalCache layout changed: {layout}"
        )

    paths = {path.target: path for path in report.installation_paths}
    if set(paths) != set(EXPECTED_PATHS):
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL installation targets changed"
        )
    for target, expected in EXPECTED_PATHS.items():
        actual = tuple(
            (fact.condition, fact.branch_taken)
            for fact in paths[target].branch_facts
        )
        if actual != expected:
            raise LoadGlobalConstructionCodegenError(
                f"{target} selector path changed"
            )

    writes = tuple(
        (write.target, write.field, write.value)
        for write in report.cache_writes
    )
    expected_writes = (
        (MODULE_TARGET, "index", "( uint16_t ) index"),
        (
            MODULE_TARGET,
            "module_keys_version",
            "( uint16_t ) keys_version",
        ),
        (BUILTIN_TARGET, "index", "( uint16_t ) index"),
        (
            BUILTIN_TARGET,
            "module_keys_version",
            "( uint16_t ) globals_version",
        ),
        (
            BUILTIN_TARGET,
            "builtin_keys_version",
            "( uint16_t ) builtins_version",
        ),
    )
    if writes != expected_writes:
        raise LoadGlobalConstructionCodegenError(
            f"LOAD_GLOBAL target-specific cache writes changed: {writes}"
        )

    bindings = tuple(
        (
            binding.target,
            binding.field,
            binding.written_value,
            binding.reader_uop,
            binding.reader_name,
            binding.offset,
            binding.size,
        )
        for binding in report.cache_bindings
    )
    expected_bindings = (
        (
            MODULE_TARGET,
            "module_keys_version",
            "( uint16_t ) keys_version",
            "_LOAD_GLOBAL_MODULE",
            "version",
            1,
            1,
        ),
        (
            MODULE_TARGET,
            "index",
            "( uint16_t ) index",
            "_LOAD_GLOBAL_MODULE",
            "index",
            3,
            1,
        ),
        (
            BUILTIN_TARGET,
            "module_keys_version",
            "( uint16_t ) globals_version",
            "_GUARD_GLOBALS_VERSION",
            "version",
            1,
            1,
        ),
        (
            BUILTIN_TARGET,
            "builtin_keys_version",
            "( uint16_t ) builtins_version",
            "_LOAD_GLOBAL_BUILTINS",
            "version",
            2,
            1,
        ),
        (
            BUILTIN_TARGET,
            "index",
            "( uint16_t ) index",
            "_LOAD_GLOBAL_BUILTINS",
            "index",
            3,
            1,
        ),
    )
    if bindings != expected_bindings:
        raise LoadGlobalConstructionCodegenError(
            f"LOAD_GLOBAL cache write/read join changed: {bindings}"
        )

    generic = report.generic_load
    if (
        generic.source_file != "Python/bytecodes.c"
        or generic.op != "_LOAD_GLOBAL"
        or "_PyEval_LoadGlobalStackRef" not in generic.helper_call
        or "PyStackRef_IsNull" not in generic.error_check
        or not (
            generic.source_line < generic.helper_line < generic.error_line
        )
    ):
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL generic-step evidence changed"
        )

    module = paths[MODULE_TARGET]
    builtin = paths[BUILTIN_TARGET]
    return f'''(** Generated from CPython's LOAD_GLOBAL installer, cache layout,
    generic bytecode, and specialized execution IR in CPython
    {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_load_global Require Import LoadGlobal.

Import ListNotations.
Open Scope string_scope.

Module LoadGlobalConstructionExtracted.
  Import CPythonLoadGlobal.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source_file : string :=
    {_rocq_string(report.construction_source_file)}.
  Definition layout_source_file : string :=
    {_rocq_string(report.layout_source_file)}.
  Definition bytecode_source_file : string :=
    {_rocq_string(report.bytecode_source_file)}.
  Definition construction_function : string :=
    {_rocq_string(report.construction_function)}.
  Definition wrapper_function : string :=
    {_rocq_string(report.wrapper_function)}.
  Definition cache_field_names : list string :=
    {_string_list([field.name for field in report.cache_layout])}.
  Definition cache_offsets : list nat :=
    {_nat_list([field.offset for field in report.cache_layout])}.
  Definition cache_sizes : list nat :=
    {_nat_list([field.size for field in report.cache_layout])}.
  Definition cache_write_targets : list string :=
    {_string_list([write.target for write in report.cache_writes])}.
  Definition cache_write_fields : list string :=
    {_string_list([write.field for write in report.cache_writes])}.
  Definition cache_written_values : list string :=
    {_string_list([write.value for write in report.cache_writes])}.
  Definition cache_writer_lines : list nat :=
    {_nat_list([write.source_line for write in report.cache_writes])}.
  Definition cache_reader_uops : list string :=
    {_string_list([binding.reader_uop for binding in report.cache_bindings])}.
  Definition cache_reader_names : list string :=
    {_string_list([binding.reader_name for binding in report.cache_bindings])}.
  Definition cache_reader_offsets : list nat :=
    {_nat_list([binding.offset for binding in report.cache_bindings])}.
  Definition generic_op : string := {_rocq_string(generic.op)}.
  Definition generic_op_line : nat := {generic.source_line}.
  Definition generic_helper_line : nat := {generic.helper_line}.
  Definition generic_error_line : nat := {generic.error_line}.
  Definition module_install_line : nat := {module.source_line}.
  Definition module_branch_conditions : list string :=
    {_string_list([fact.condition for fact in module.branch_facts])}.
  Definition module_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in module.branch_facts])}.
  Definition builtin_install_line : nat := {builtin.source_line}.
  Definition builtin_branch_conditions : list string :=
    {_string_list([fact.condition for fact in builtin.branch_facts])}.
  Definition builtin_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in builtin.branch_facts])}.
  Definition remaining_trusted_contracts : list string :=
    {_string_list(list(report.remaining_trusted_contracts))}.

  Inductive SuccessfulSourcePath : LoadGlobalKind -> Prop :=
  | source_module_path : SuccessfulSourcePath LoadModule
  | source_builtin_path : SuccessfulSourcePath LoadBuiltin.

  (** [installed_cache_relation] is the explicit hybrid contract connecting
      the extracted C construction path to the mathematical dictionary model.
      In particular it carries name/index provenance, which numeric version
      equality alone cannot establish. *)
  Record InstalledInput (kind : LoadGlobalKind) : Type := {{
    installed_cache : Cache;
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
    installed_cache_relation :
      installation_precondition kind installed_cache installed_state;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind
        (installed_cache kind input) (installed_state kind input).
  Proof. intros kind input. exact (installed_cache_relation kind input). Qed.

  Theorem source_generic_step_sound :
    forall kind (input : InstalledInput kind),
      guard_load_global kind
        (installed_cache kind input) (installed_state kind input) = true ->
      contextual_refinement
        (specialized_load_global kind
          (installed_cache kind input) (installed_state kind input))
        (generic_load_global (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply load_global_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End LoadGlobalConstructionExtracted.

Print Assumptions
  LoadGlobalConstructionExtracted.source_installation_sound.
Print Assumptions
  LoadGlobalConstructionExtracted.source_generic_step_sound.
'''
