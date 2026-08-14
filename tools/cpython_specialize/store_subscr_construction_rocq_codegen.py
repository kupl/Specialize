from __future__ import annotations

from .store_subscr_construction import (
    STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION,
    STORE_SUBSCR_SEMANTIC_PROFILES,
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


def _suffix(value: str) -> str:
    return "".join(
        character if character.isalnum() else "_" for character in value
    )


def generate_store_subscr_construction_rocq(
    report: StoreSubscrConstructionReport,
) -> str:
    if report.schema_version != STORE_SUBSCR_CONSTRUCTION_SCHEMA_VERSION:
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR construction schema changed"
        )
    paths = {path.target: path for path in report.installation_paths}
    if not paths or len(paths) != len(report.installation_paths):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR installation targets are missing/ambiguous"
        )
    if len({path.action.semantic_kind for path in paths.values()}) != len(paths):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR semantic variants are ambiguous"
        )
    profiles = {
        profile.semantic_kind: profile
        for profile in STORE_SUBSCR_SEMANTIC_PROFILES
    }
    if {path.action.semantic_kind for path in paths.values()} != set(profiles):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR semantic action set changed"
        )
    for path in paths.values():
        if not path.branch_facts:
            raise StoreSubscrConstructionCodegenError(
                f"{path.target} selector path changed"
            )
        action = path.action
        profile = profiles[action.semantic_kind]
        contracts = frozenset(action.atomic_contract_ids)
        fields = frozenset(action.field_kinds)
        if (
            not frozenset(profile.required_atomic_contracts) <= contracts
            or frozenset(profile.forbidden_atomic_contracts) & contracts
            or not frozenset(profile.required_field_kinds) <= fields
            or action.variant_id != profile.variant_id
            or action.rocq_kind != profile.rocq_kind
            or action.execution_protocol != profile.execution_protocol
            or any(not value for value in (
                action.source_effect_semantic_hash,
                action.atomic_contract_hash,
                action.source_content_hash,
                action.interprocedural_dataflow_hash,
            ))
        ):
            raise StoreSubscrConstructionCodegenError(
                "STORE_SUBSCR semantic action evidence changed"
            )

    generic = report.generic_store
    if not {
        "exception-boundary",
        "generic-item-assignment",
        "stackref-borrow-projection",
        "stackref-ownership",
    } <= frozenset(generic.atomic_contract_ids) or not (
        generic.decref_precedes_error_check
    ):
        raise StoreSubscrConstructionCodegenError(
            "STORE_SUBSCR generic semantic evidence changed"
        )

    path_defs = []
    constructors = []
    for index, path in enumerate(paths.values()):
        name = _suffix(path.action.variant_id)
        path_defs.append(
            f'''  Definition {name}_install_line : nat := {path.source_line}.
  Definition {name}_branch_conditions : list string :=
    {_string_list([fact.condition for fact in path.branch_facts])}.
  Definition {name}_branch_directions : list bool :=
    {_bool_list([fact.branch_taken for fact in path.branch_facts])}.
  Definition {name}_fast_line : nat := {path.action.source_line}.'''
        )
        constructors.append(
            f"  | source_{name}_path : SuccessfulSourcePath "
            f"{path.action.rocq_kind}"
            + ("." if index == len(paths) - 1 else "")
        )

    return f'''(** Generated from semantic SourceEffectIR components in CPython
    {report.cpython_version} ({report.commit}). Concrete source names below are
    diagnostic provenance only. Do not edit. *)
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

{chr(10).join(path_defs)}

  Inductive SuccessfulSourcePath : StoreSubscrKind -> Prop :=
{chr(10).join(constructors)}

  Record InstalledInput (kind : StoreSubscrKind) : Type := {{
    installed_state : State;
    installed_source_path : SuccessfulSourcePath kind;
  }}.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact I. Qed.

  (** Emitted after checking the complete installer, generic assignment,
      ownership/error ordering, and selected list/dict action-effect graphs. *)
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
