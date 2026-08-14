from __future__ import annotations

from .load_global_construction import (
    LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION,
    LOAD_GLOBAL_SEMANTIC_PROFILES,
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
    if report.schema_version != LOAD_GLOBAL_CONSTRUCTION_SCHEMA_VERSION:
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL construction schema changed"
        )
    if not report.wrapper_uses_two_object_critical_section:
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL wrapper synchronization changed"
        )
    layout = {
        (field.name, field.offset, field.size)
        for field in report.cache_layout
    }
    if report.cache_size <= 0 or any(
        (binding.field, binding.offset, binding.size) not in layout
        for binding in report.cache_bindings
    ):
        raise LoadGlobalConstructionCodegenError(
            f"_PyLoadGlobalCache layout changed: {layout}"
        )

    paths = {path.target: path for path in report.installation_paths}
    profiles = {
        profile.semantic_kind: profile
        for profile in LOAD_GLOBAL_SEMANTIC_PROFILES
    }
    if (
        not paths
        or len(paths) != len(report.installation_paths)
        or {path.action.semantic_kind for path in paths.values()}
        != set(profiles)
    ):
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL installation targets changed"
        )
    for path in paths.values():
        profile = profiles[path.action.semantic_kind]
        if (
            not path.branch_facts
            or path.action.variant_id != profile.variant_id
            or path.action.installation_invariant
            != profile.installation_invariant
            or path.action.producer_consumer_protocol
            != profile.producer_consumer_protocol
            or any(not value for value in (
                path.action.source_effect_semantic_hash,
                path.action.atomic_contract_hash,
                path.action.source_content_hash,
                path.action.interprocedural_dataflow_hash,
            ))
        ):
            raise LoadGlobalConstructionCodegenError(
                f"{path.target} selector path changed"
            )

    writes = {
        (write.target, write.field) for write in report.cache_writes
    }
    consumed = {
        (binding.target, binding.field) for binding in report.cache_bindings
    }
    if writes != consumed:
        raise LoadGlobalConstructionCodegenError(
            f"LOAD_GLOBAL target-specific cache writes changed: {writes}"
        )

    generic = report.generic_load
    if (
        not {
            "exception-boundary", "generic-global-lookup",
            "namespace-projection",
        } <= frozenset(generic.atomic_contract_ids)
        or not generic.binding_capability
    ):
        raise LoadGlobalConstructionCodegenError(
            "LOAD_GLOBAL generic-step evidence changed"
        )

    module = next(
        path for path in paths.values()
        if path.action.semantic_kind == "globals-hit"
    )
    builtin = next(
        path for path in paths.values()
        if path.action.semantic_kind == "builtins-fallback"
    )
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
