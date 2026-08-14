from __future__ import annotations

from .store_attr_construction import (
    STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION,
    STORE_ATTR_SEMANTIC_PROFILES,
    StoreAttrConstructionReport,
)


class StoreAttrConstructionCodegenError(RuntimeError):
    pass


def _rocq_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _string_list(values: list[str]) -> str:
    return "[" + "; ".join(_rocq_string(value) for value in values) + "]"


def _nat_list(values: list[int]) -> str:
    return "[" + "; ".join(str(value) for value in values) + "]"


def generate_store_attr_construction_rocq(
    report: StoreAttrConstructionReport,
) -> str:
    if report.schema_version != STORE_ATTR_CONSTRUCTION_SCHEMA_VERSION:
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR construction schema changed"
        )
    if len(report.installation_paths) != len(STORE_ATTR_SEMANTIC_PROFILES):
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR installation paths are incomplete or ambiguous"
        )
    paths_by_kind = {
        path.action.semantic_kind: path for path in report.installation_paths
    }
    if set(paths_by_kind) != {
        profile.semantic_kind for profile in STORE_ATTR_SEMANTIC_PROFILES
    }:
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR semantic action set changed"
        )

    layout = {
        (field.name, field.offset, field.size) for field in report.cache_layout
    }
    if (
        not report.cache_layout
        or report.cache_size
        != max(field.offset + field.size for field in report.cache_layout)
    ):
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR cache layout changed"
        )

    wanted_capabilities = {report.generic_store.binding_capability}
    for profile in STORE_ATTR_SEMANTIC_PROFILES:
        path = paths_by_kind[profile.semantic_kind]
        action = path.action
        contracts = frozenset(action.atomic_contract_ids)
        if (
            action.variant_id != profile.variant_id
            or action.rocq_kind != profile.rocq_kind
            or not frozenset(profile.required_action_contracts) <= contracts
            or frozenset(profile.forbidden_action_contracts) & contracts
            or action.installation_invariant != profile.installation_invariant
            or action.producer_consumer_protocol
            != profile.producer_consumer_protocol
            or action.stability_protocol != profile.stability_protocol
            or action.execution_protocol != profile.execution_protocol
            or action.remaining_contract_indexes
            != profile.remaining_contract_indexes
            or any(not value for value in (
                action.source_effect_semantic_hash,
                action.atomic_contract_hash,
                action.source_content_hash,
                action.interprocedural_dataflow_hash,
            ))
        ):
            raise StoreAttrConstructionCodegenError(
                "STORE_ATTR semantic action component changed"
            )
        if (
            len(path.cache_bindings) != 2
            or {binding.field_kind for binding in path.cache_bindings}
            != {"cache-index", "cache-version"}
            or any(
                (binding.field, binding.offset, binding.size) not in layout
                for binding in path.cache_bindings
            )
        ):
            raise StoreAttrConstructionCodegenError(
                "STORE_ATTR cache producer/consumer agreement changed"
            )
        wanted_capabilities.update((
            f"store-attr-action-profile:{action.semantic_kind}",
            path.route_binding_capability,
            path.context_binding_capability,
            *(binding.binding_capability for binding in path.cache_bindings),
        ))

    generic = report.generic_store
    if not {
        "exception-boundary", "generic-attribute-assignment",
        "indexed-static-read", "stackref-ownership",
    } <= frozenset(generic.atomic_contract_ids):
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR generic semantic component changed"
        )
    bindings = tuple(
        binding for binding in report.source_effect_bindings
        if binding.capability in wanted_capabilities
    )
    if (
        {binding.capability for binding in bindings} != wanted_capabilities
        or len(bindings) != len(wanted_capabilities)
        or any(not value for binding in bindings for value in (
            binding.source_effect_semantic_hash,
            binding.atomic_contract_hash,
            binding.source_content_hash,
            binding.interprocedural_binding_hash,
        ))
    ):
        raise StoreAttrConstructionCodegenError(
            "STORE_ATTR SourceEffect binding is incomplete or ambiguous"
        )

    paths = sorted(
        report.installation_paths, key=lambda path: path.action.rocq_kind
    )
    return f'''(** Generated from semantic STORE_ATTR construction components
    in CPython {report.cpython_version} ({report.commit}). Do not edit. *)
From Stdlib Require Import List String Arith.
From CRIS.cpython_store_attr Require Import StoreAttr.

Import ListNotations.
Open Scope string_scope.

Module StoreAttrConstructionExtracted.
  Import CPythonStoreAttr.

  Definition source_version : string := {_rocq_string(report.cpython_version)}.
  Definition source_commit : string := {_rocq_string(report.commit)}.
  Definition construction_source_files : list string :=
    {_string_list(list(dict.fromkeys(path.source_file for path in paths)))}.
  Definition execution_source_file : string :=
    {_rocq_string(report.execution_source_file)}.
  Definition layout_source_file : string :=
    {_rocq_string(report.layout_source_file)}.
  Definition semantic_variants : list string :=
    {_string_list([path.action.semantic_kind for path in paths])}.
  Definition installation_lines : list nat :=
    {_nat_list([path.source_line for path in paths])}.
  Definition cache_field_names : list string :=
    {_string_list([field.name for field in report.cache_layout])}.
  Definition cache_offsets : list nat :=
    {_nat_list([field.offset for field in report.cache_layout])}.
  Definition cache_sizes : list nat :=
    {_nat_list([field.size for field in report.cache_layout])}.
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
